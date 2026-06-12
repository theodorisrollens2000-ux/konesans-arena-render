from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Max, Sum, Q
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from datetime import timedelta, date
from decimal import Decimal
import json

from django.contrib.auth.models import User
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required

from .models import (
    Category, Question, QuizSession, Answer, Challenge,
    Sponsor, Tournament, TournamentRegistration, PrivateRoom,
    PrivateRoomScore, Payment, LocalAd, PlayerProfile,
    ContestAddon, ContestAddonSelection,
    OrganizerProfile, SubscriptionPlan, OrganizerSubscription, PlanService,
    MatchCreditPack, CreditPurchase,
    Match, MatchParticipant, OrganizerRating, PlatformRevenue
)
from .payments import (
    PaymentGatewayError,
    PaymentGatewayNotConfigured,
    start_moncash_checkout,
    verify_moncash_payment,
)
from .services.ledger import ensure_match_financial_records


# ── HELPERS ──

def get_or_create_profile(name):
    profile, _ = PlayerProfile.objects.get_or_create(player_name=name)
    return profile


def update_profile_quiz(name, score):
    p = get_or_create_profile(name)
    p.games_played += 1
    p.total_score += score
    if score > p.best_score:
        p.best_score = score
    p.save()


QUESTION_POINT_DEFAULTS = {
    'fasil': 20,
    'mwayen': 30,
    'difisil': 50,
}

QUESTION_TIME_DEFAULTS = {
    'fasil': 20,
    'mwayen': 30,
    'difisil': 45,
}


def question_points(question):
    return int(getattr(question, 'points', 0) or QUESTION_POINT_DEFAULTS.get(question.difficulty, 30))


def question_time_limit(question, fallback=30):
    points = question_points(question)
    if points >= 100:
        return 60
    if points >= 50:
        return 45
    return int(QUESTION_TIME_DEFAULTS.get(question.difficulty, fallback or 30))


def question_payload(question, time_limit=None):
    resolved_time_limit = question_time_limit(question, time_limit or 30)
    return {
        'id': question.id,
        'text': question.text,
        'difficulty': question.difficulty,
        'points': question_points(question),
        'time_limit': resolved_time_limit,
        'options': [
            {'key': 'a', 'text': question.option_a},
            {'key': 'b', 'text': question.option_b},
            {'key': 'c', 'text': question.option_c},
            {'key': 'd', 'text': question.option_d},
        ],
    }


def total_possible_points(question_ids):
    questions = Question.objects.filter(id__in=question_ids)
    return sum(question_points(question) for question in questions)


def mark_question_started(request, scope, question_id):
    request.session[f'{scope}_question_id'] = question_id
    request.session[f'{scope}_question_started_at'] = timezone.now().isoformat()
    request.session.modified = True


def elapsed_for_answer(request, scope, question_id, time_limit):
    started_question_id = request.session.get(f'{scope}_question_id')
    started_at_raw = request.session.get(f'{scope}_question_started_at')
    elapsed = time_limit

    if started_question_id == question_id and started_at_raw:
        try:
            started_at = timezone.datetime.fromisoformat(started_at_raw)
            if timezone.is_naive(started_at):
                started_at = timezone.make_aware(started_at, timezone.get_current_timezone())
            elapsed = int((timezone.now() - started_at).total_seconds())
        except (TypeError, ValueError):
            elapsed = time_limit

    return max(0, min(elapsed, time_limit))


def timed_question_score(question, is_correct, elapsed_seconds, time_limit):
    max_points = question_points(question)
    if not is_correct:
        return 0

    safe_limit = max(int(time_limit or 30), 1)
    elapsed = max(0, min(int(elapsed_seconds or safe_limit), safe_limit))
    remaining_ratio = (safe_limit - elapsed) / safe_limit
    score = round(max_points * (0.5 + (remaining_ratio * 0.5)))
    return max(1, min(max_points, score))


def score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, total_score):
    return {
        'correct': is_correct,
        'correct_answer': question.correct_answer,
        'explanation': question.explanation,
        'points_awarded': points_awarded,
        'question_points': question_points(question),
        'answered_in': elapsed_seconds,
        'time_limit': time_limit,
        'score': total_score,
    }


def money_amount(value):
    return Decimal(value or 0).quantize(Decimal('0.01'))


def frontend_url(path):
    base_url = getattr(settings, 'FRONTEND_BASE_URL', 'http://127.0.0.1:3001').rstrip('/')
    normalized_path = path if str(path).startswith('/') else f'/{path}'
    return f'{base_url}{normalized_path}'


def sync_player_earnings(player_name):
    profile = get_or_create_profile(player_name)
    match_total = MatchParticipant.objects.filter(
        player_name=player_name,
        prize_won__isnull=False,
    ).aggregate(total=Sum('prize_won'))['total'] or Decimal('0')
    tournament_total = TournamentRegistration.objects.filter(
        player_name=player_name,
        prize_won__isnull=False,
    ).aggregate(total=Sum('prize_won'))['total'] or Decimal('0')
    profile.total_earnings = money_amount(match_total + tournament_total)
    profile.save(update_fields=['total_earnings', 'last_active'])
    return profile


def match_prize_amounts(match):
    if match.entry_fee <= 0:
        return {}
    return {
        1: money_amount(match.first_prize),
        2: money_amount(match.second_prize),
        3: money_amount(match.third_prize),
    }


def finalize_match_results(match, completed_at=None):
    completed_at = completed_at or timezone.now()
    with transaction.atomic():
        match = Match.objects.select_for_update().get(pk=match.pk)
        ranked = list(
            MatchParticipant.objects.select_for_update()
            .filter(match=match, status='approved', score__isnull=False)
            .order_by('-score', 'time_taken_seconds', 'played_at', 'registered_at', 'id')
        )
        prize_by_rank = match_prize_amounts(match)
        affected_players = set()

        for position, participant in enumerate(ranked, 1):
            prize_won = prize_by_rank.get(position, Decimal('0.00'))
            update_fields = []
            if participant.position != position:
                participant.position = position
                update_fields.append('position')
            if participant.prize_won != prize_won:
                participant.prize_won = prize_won
                update_fields.append('prize_won')
            if update_fields:
                participant.save(update_fields=update_fields)
            affected_players.add(participant.player_name)

        unfinished = MatchParticipant.objects.select_for_update().filter(
            match=match,
            status='approved',
            score__isnull=True,
        )
        for participant in unfinished:
            update_fields = []
            if participant.position is not None:
                participant.position = None
                update_fields.append('position')
            if participant.prize_won is not None:
                participant.prize_won = None
                update_fields.append('prize_won')
            if update_fields:
                participant.save(update_fields=update_fields)

        if match.entry_fee > 0:
            PlatformRevenue.objects.update_or_create(
                match=match,
                defaults={
                    'total_collected': money_amount(match.total_prize_pool),
                    'platform_fee_amount': money_amount(match.platform_fee),
                    'organizer_net': money_amount(match.organizer_share),
                },
            )

        if match.status not in ['completed', 'cancelled', 'expired']:
            match.status = 'completed'
            match.completed_at = completed_at
            match.save(update_fields=['status', 'completed_at', 'updated_at'])
        elif match.status == 'completed' and not match.completed_at:
            match.completed_at = completed_at
            match.save(update_fields=['completed_at', 'updated_at'])

    if match.entry_fee > 0:
        ensure_match_financial_records(match)

    for player_name in affected_players:
        sync_player_earnings(player_name)

    return ranked


def maybe_start_gateway_checkout(request, payment):
    if payment.method != 'moncash':
        return None

    try:
        checkout_url = start_moncash_checkout(payment, request)
    except PaymentGatewayNotConfigured:
        return None
    except PaymentGatewayError as exc:
        payment.admin_notes = f'MonCash checkout failed: {exc}'
        payment.save(update_fields=['admin_notes'])
        return None

    return redirect(checkout_url)


def mark_related_payment_verified(payment):
    if payment.tournament:
        registration = payment.tournament.registrations.filter(
            player_name=payment.player_name,
            phone=payment.phone,
        ).order_by('-registered_at').first()
        if registration:
            registration.payment_verified = True
            registration.payment_reference = payment.gateway_transaction_id or payment.gateway_order_id
            registration.save(update_fields=['payment_verified', 'payment_reference'])


DAY_NAMES_HT = ['Lendi', 'Madi', 'Mèkredi', 'Jedi', 'Vandredi', 'Samdi', 'Dimanch']
MONTH_NAMES_HT = [
    '', 'Janvye', 'Fevriye', 'Mas', 'Avril', 'Me', 'Jen',
    'Jiyè', 'Out', 'Septanm', 'Oktòb', 'Novanm', 'Desanm'
]


def format_home_event_date(event_datetime, now):
    event_local = timezone.localtime(event_datetime)
    today = timezone.localtime(now).date()
    event_date = event_local.date()

    if event_date == today:
        return 'Jodi a'
    if event_date == today + timedelta(days=1):
        return 'Demen'

    day_name = DAY_NAMES_HT[event_local.weekday()]
    month_name = MONTH_NAMES_HT[event_local.month]
    return f'{day_name} {event_local.day} {month_name} {event_local.year}'


def format_home_event_time(event_datetime):
    event_local = timezone.localtime(event_datetime)
    return event_local.strftime('%I:%M %p').lstrip('0')


def decorate_home_tournament(tournament, index, now):
    status_classes = {
        'open': 'status-open',
        'upcoming': 'status-upcoming',
        'in_progress': 'status-live',
        'completed': 'status-done',
        'closed': 'status-done',
        'cancelled': 'status-done',
    }
    action_labels = {
        'open': 'Antre',
        'upcoming': 'Notifye mwen',
        'in_progress': 'Gade room',
        'completed': 'Rezilta',
        'closed': 'Gade detay',
        'cancelled': 'Gade detay',
    }
    display_labels = {
        'open': 'Enskripsyon ouvè',
        'upcoming': 'Ap vini',
        'in_progress': 'Live',
        'completed': 'Fini',
        'closed': 'Fini',
        'cancelled': 'Anile',
    }
    art_classes = ['art-battle', 'art-general', 'art-foot', 'art-bible']
    sponsors = list(tournament.sponsors.all())
    seconds_until_start = int((tournament.date_event - now).total_seconds())

    if tournament.status == 'in_progress':
        starts_label = 'Live kounye a'
    elif tournament.status == 'completed':
        starts_label = 'Fini'
    elif seconds_until_start <= 0:
        starts_label = 'Kòmanse'
    else:
        days = seconds_until_start // 86400
        hours = (seconds_until_start % 86400) // 3600
        minutes = (seconds_until_start % 3600) // 60
        if days:
            starts_label = f'{days}j {hours}h'
        elif hours:
            starts_label = f'{hours}h {minutes}m'
        else:
            starts_label = f'{max(minutes, 1)}m'

    tournament.status_class = status_classes.get(tournament.status, 'status-upcoming')
    tournament.art_class = art_classes[index % len(art_classes)]
    tournament.card_icon = tournament.category.icon if tournament.category else '🏆'
    tournament.display_organizer = sponsors[0].name if sponsors else 'Konesans Arena'
    tournament.starts_label = starts_label
    tournament.date_label = format_home_event_date(tournament.date_event, now)
    tournament.time_label = format_home_event_time(tournament.date_event)
    tournament.action_label = action_labels.get(tournament.status, 'Gade detay')
    tournament.home_status_label = display_labels.get(tournament.status, tournament.get_status_display())
    return tournament


def home(request):
    now = timezone.now()
    categories = Category.objects.annotate(
        question_count=Count('questions')
    ).filter(question_count__gt=0)
    top_today = QuizSession.objects.filter(
        completed=True, created_at__date=date.today()
    ).order_by('-score')[:5]
    tournament_candidates = list(
        Tournament.objects.filter(
            status__in=['open', 'upcoming', 'in_progress', 'completed']
        )
        .select_related('category')
        .prefetch_related('sponsors')
        .annotate(
            verified_participants=Count(
                'registrations',
                filter=Q(registrations__payment_verified=True),
            )
        )
        .order_by('date_event')[:12]
    )
    status_order = {'open': 0, 'upcoming': 1, 'in_progress': 2, 'completed': 3}
    active_tournaments = sorted(
        tournament_candidates,
        key=lambda t: (status_order.get(t.status, 9), t.date_event),
    )[:4]
    for index, tournament in enumerate(active_tournaments):
        decorate_home_tournament(tournament, index, now)

    sponsors = Sponsor.objects.filter(is_active=True)[:4]
    ads = LocalAd.objects.filter(is_active=True)
    top_players = PlayerProfile.objects.order_by('-best_score', '-games_played')[:3]
    home_plans = list(SubscriptionPlan.objects.filter(is_active=True).order_by('price_per_month')[:3])
    plan_titles = ['Ti Pak', 'Mwayen Pak', 'Gwo Pak']
    plan_icons = ['🚀', '👑', '💎']
    home_plan_cards = []
    for index, plan in enumerate(home_plans):
        if plan.max_questions_per_match == 0:
            question_label = 'Tout opsyon kesyon'
        else:
            question_label = f'Jiska {plan.max_questions_per_match} kesyon'
        support_label = 'Sipò priyorite' if plan.priority_support else ('Sipò rapid' if plan.import_excel else 'Sipò estanda')
        home_plan_cards.append({
            'plan': plan,
            'title': plan_titles[index] if index < len(plan_titles) else plan.name,
            'icon': plan_icons[index] if index < len(plan_icons) else '🏆',
            'featured': index == 1,
            'question_label': question_label,
            'support_label': support_label,
        })
    total_tournament_prizes = TournamentRegistration.objects.filter(
        prize_won__isnull=False
    ).aggregate(total=Sum('prize_won'))['total'] or 0
    total_match_prizes = MatchParticipant.objects.filter(
        prize_won__isnull=False
    ).aggregate(total=Sum('prize_won'))['total'] or 0
    active_tournament_prizes = sum(
        tournament.prize_1st + tournament.prize_2nd + tournament.prize_3rd
        for tournament in active_tournaments
    )
    total_prizes_awarded = total_tournament_prizes + total_match_prizes + active_tournament_prizes
    active_player_count = PlayerProfile.objects.count() + MatchParticipant.objects.values('player_name').distinct().count()
    total_contest_count = Tournament.objects.exclude(status='cancelled').count() + Match.objects.count()

    return render(request, 'quiz/home.html', {
        'categories': categories,
        'top_today': top_today,
        'active_tournaments': active_tournaments,
        'featured_tournament': active_tournaments[0] if active_tournaments else None,
        'sponsors': sponsors,
        'ads': ads,
        'top_players': top_players,
        'home_plans': home_plans,
        'home_plan_cards': home_plan_cards,
        'active_player_count': active_player_count,
        'total_tournament_count': total_contest_count,
        'total_prizes_awarded': total_prizes_awarded,
    })


# ── FREE QUIZ ──

def start_quiz(request):
    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        category_id = request.POST.get('category', '')
        if not player_name:
            return render(request, 'quiz/home.html', {
                'error': 'Antre non w oswa pseudo w.',
                'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
            })
        session = QuizSession.objects.create(
            player_name=player_name,
            category_id=category_id if category_id else None,
            total_questions=10,
        )
        request.session['quiz_session_id'] = session.session_id
        return redirect('quiz_play', session_id=session.session_id)
    return redirect('home')


def quiz_play(request, session_id):
    session = get_object_or_404(QuizSession, session_id=session_id)
    if session.completed:
        return redirect('quiz_result', session_id=session_id)

    questions = Question.objects.all()
    if session.category:
        questions = questions.filter(category=session.category)
    questions = questions.order_by('?')[:session.total_questions]

    question_list = list(questions)
    request.session['question_ids'] = [q.id for q in question_list]
    request.session['current_q'] = 0

    if not question_list:
        return render(request, 'quiz/home.html', {
            'error': 'Pa gen kesyon pou kategori sa a ankò.',
            'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
        })

    first = question_list[0]
    first_time_limit = question_time_limit(first, 30)
    mark_question_started(request, 'quiz', first.id)
    return render(request, 'quiz/play.html', {
        'session': session,
        'question': first,
        'question_index': 0,
        'total': len(question_list),
        'max_score': total_possible_points(request.session['question_ids']),
        'time_limit': first_time_limit,
    })


def get_question_data(request, session_id):
    session = get_object_or_404(QuizSession, session_id=session_id)
    question_ids = request.session.get('question_ids', [])
    current_q = request.session.get('current_q', 0)

    if current_q >= len(question_ids) or session.completed:
        return JsonResponse({'done': True, 'redirect': f'/result/{session_id}/'})

    question = get_object_or_404(Question, id=question_ids[current_q])
    mark_question_started(request, 'quiz', question.id)
    return JsonResponse({
        'done': False,
        'question_index': current_q,
        'total': len(question_ids),
        'question': question_payload(question),
    })


def submit_answer(request, session_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid method'}, status=405)

    session = get_object_or_404(QuizSession, session_id=session_id)
    if session.completed:
        return JsonResponse({'done': True, 'redirect': f'/result/{session_id}/'})

    data = json.loads(request.body)
    question_id = data.get('question_id')
    selected = data.get('answer', '').lower()

    question_ids = request.session.get('question_ids', [])
    current_q = request.session.get('current_q', 0)

    question = get_object_or_404(Question, id=question_id)
    is_correct = selected == question.correct_answer
    time_limit = question_time_limit(question, 30)
    elapsed_seconds = elapsed_for_answer(request, 'quiz', question.id, time_limit)
    points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)

    Answer.objects.create(session=session, question=question, selected_answer=selected, is_correct=is_correct)

    if is_correct:
        session.score += points_awarded
        session.save(update_fields=['score'])

    request.session['current_q'] = current_q + 1
    next_q = current_q + 1

    if next_q >= len(question_ids):
        session.completed = True
        session.total_questions = total_possible_points(question_ids)
        session.save(update_fields=['completed', 'total_questions'])
        return JsonResponse({
            **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, session.score),
            'done': True,
            'redirect': f'/result/{session_id}/',
        })

    next_question = get_object_or_404(Question, id=question_ids[next_q])
    mark_question_started(request, 'quiz', next_question.id)
    return JsonResponse({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, session.score),
        'done': False,
        'next_question': question_payload(next_question),
        'question_index': next_q, 'total': len(question_ids),
    })


def quiz_result(request, session_id):
    session = get_object_or_404(QuizSession, session_id=session_id)
    answers = session.answers.select_related('question')
    total = session.total_questions
    score = session.score
    percentage = int((score / total) * 100) if total > 0 else 0
    share_text = f"Konesans Battle! M fè {score}/{total} ({percentage}%). Defye m! https://konesansbattle.com"
    return render(request, 'quiz/result.html', {
        'session': session, 'answers': answers, 'score': score,
        'total': total, 'percentage': percentage, 'share_text': share_text,
    })


# ── LEADERBOARD ──

def leaderboard(request):
    period = request.GET.get('period', 'today')
    today = date.today()

    if period == 'weekly':
        start_week = today - timedelta(days=today.weekday())
        sessions = PlayerProfile.objects.filter(last_active__date__gte=start_week)
    elif period == 'all':
        sessions = PlayerProfile.objects.all()
    else:
        sessions = PlayerProfile.objects.filter(last_active__date=today)

    sessions_data = sessions.order_by('-best_score', '-games_played')[:20]

    return render(request, 'quiz/leaderboard.html', {
        'sessions': sessions_data, 'period': period,
    })


# ── CHALLENGE ──

def create_challenge(request):
    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        category_id = request.POST.get('category', '')
        if not player_name:
            return render(request, 'quiz/create_challenge.html', {
                'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
                'error': 'Antre non w.',
            })
        challenge = Challenge.objects.create(challenger_name=player_name, category_id=category_id or None)
        session = QuizSession.objects.create(player_name=player_name, category_id=category_id or None, total_questions=10)
        request.session['challenge_code'] = challenge.challenge_code
        request.session['quiz_session_id'] = session.session_id
        return redirect('quiz_play_challenge', challenge_code=challenge.challenge_code, session_id=session.session_id)

    return render(request, 'quiz/create_challenge.html', {
        'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
    })


def quiz_play_challenge(request, challenge_code, session_id):
    challenge = get_object_or_404(Challenge, challenge_code=challenge_code)
    session = get_object_or_404(QuizSession, session_id=session_id)
    if session.completed:
        return redirect('challenge_result', challenge_code=challenge_code)

    questions = Question.objects.all()
    if challenge.category:
        questions = questions.filter(category=challenge.category)
    questions = questions.order_by('?')[:session.total_questions]
    question_list = list(questions)
    request.session['challenge_question_ids'] = [q.id for q in question_list]
    request.session['challenge_current_q'] = 0

    if not question_list:
        return redirect('home')

    first = question_list[0]
    first_time_limit = question_time_limit(first, 30)
    challenge_scope = f'challenge_{session.session_id}'
    mark_question_started(request, challenge_scope, first.id)
    return render(request, 'quiz/play_challenge.html', {
        'challenge': challenge, 'session': session,
        'question': first, 'question_index': 0, 'total': len(question_list),
        'max_score': total_possible_points(request.session['challenge_question_ids']),
        'time_limit': first_time_limit,
    })


def get_challenge_question(request, challenge_code, session_id):
    session = get_object_or_404(QuizSession, session_id=session_id)
    question_ids = request.session.get('challenge_question_ids', [])
    current_q = request.session.get('challenge_current_q', 0)
    if current_q >= len(question_ids) or session.completed:
        return JsonResponse({'done': True, 'redirect': f'/challenge/{challenge_code}/result/'})
    question = get_object_or_404(Question, id=question_ids[current_q])
    mark_question_started(request, f'challenge_{session.session_id}', question.id)
    return JsonResponse({
        'done': False, 'question_index': current_q, 'total': len(question_ids),
        'question': question_payload(question),
    })


def submit_challenge_answer(request, challenge_code, session_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid'}, status=405)
    challenge = get_object_or_404(Challenge, challenge_code=challenge_code)
    session = get_object_or_404(QuizSession, session_id=session_id)
    if session.completed:
        return JsonResponse({'done': True, 'redirect': f'/challenge/{challenge_code}/result/'})
    data = json.loads(request.body)
    question_id = data.get('question_id')
    selected = data.get('answer', '').lower()
    question_ids = request.session.get('challenge_question_ids', [])
    current_q = request.session.get('challenge_current_q', 0)
    question = get_object_or_404(Question, id=question_id)
    is_correct = selected == question.correct_answer
    challenge_scope = f'challenge_{session.session_id}'
    time_limit = question_time_limit(question, 30)
    elapsed_seconds = elapsed_for_answer(request, challenge_scope, question.id, time_limit)
    points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)
    Answer.objects.create(session=session, question=question, selected_answer=selected, is_correct=is_correct)
    if is_correct:
        session.score += points_awarded
        session.save(update_fields=['score'])
    request.session['challenge_current_q'] = current_q + 1
    next_q = current_q + 1
    if next_q >= len(question_ids):
        session.completed = True
        session.total_questions = total_possible_points(question_ids)
        session.save(update_fields=['completed', 'total_questions'])
        if session.player_name == challenge.challenger_name and not challenge.challenged_name:
            challenge.challenger_score = session.score
        else:
            challenge.challenged_score = session.score
            challenge.challenged_name = session.player_name
            challenge.completed = True
        challenge.save()
        return JsonResponse({
            **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, session.score),
            'done': True,
            'redirect': f'/challenge/{challenge_code}/result/'})
    next_question = get_object_or_404(Question, id=question_ids[next_q])
    mark_question_started(request, challenge_scope, next_question.id)
    return JsonResponse({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, session.score),
        'done': False,
        'next_question': question_payload(next_question),
        'question_index': next_q, 'total': len(question_ids),
    })


def challenge_result(request, challenge_code):
    challenge = get_object_or_404(Challenge, challenge_code=challenge_code)
    share_msg = f'M fè {challenge.challenger_score} pwen nan Konesans Battle! Defye m: https://konesansbattle.com/challenge/{challenge.challenge_code}/'
    return render(request, 'quiz/challenge_result.html', {'challenge': challenge, 'share_msg': share_msg})


def challenge_accept(request, challenge_code):
    challenge = get_object_or_404(Challenge, challenge_code=challenge_code)
    if challenge.completed:
        return render(request, 'quiz/challenge_result.html', {'challenge': challenge, 'already_done': True})
    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        if not player_name:
            return render(request, 'quiz/challenge_accept.html', {'challenge': challenge, 'error': 'Antre non w.'})
        session = QuizSession.objects.create(player_name=player_name, category=challenge.category, total_questions=10)
        request.session['challenge_code'] = challenge.challenge_code
        request.session['quiz_session_id'] = session.session_id
        return redirect('quiz_play_challenge', challenge_code=challenge_code, session_id=session.session_id)
    return render(request, 'quiz/challenge_accept.html', {'challenge': challenge})


# ── TOURNAMENTS ──

def tournament_list(request):
    tournaments = Tournament.objects.filter(status__in=['upcoming', 'open', 'closed', 'in_progress'])
    past = Tournament.objects.filter(status='completed').order_by('-date_event')[:5]
    return render(request, 'quiz/tournament_list.html', {
        'tournaments': tournaments,
        'past': past,
    })


def tournament_detail(request, slug):
    tournament = get_object_or_404(Tournament, slug=slug)
    registrations = tournament.registrations.filter(payment_verified=True).order_by('-score')
    return render(request, 'quiz/tournament_detail.html', {
        'tournament': tournament,
        'registrations': registrations,
        'sponsors': tournament.sponsors.filter(is_active=True),
    })


def tournament_register(request, slug):
    tournament = get_object_or_404(Tournament, slug=slug)
    if tournament.status not in ['open', 'upcoming']:
        return redirect('tournament_detail', slug=slug)

    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        phone = request.POST.get('phone', '').strip()
        payment_method = request.POST.get('payment_method', 'moncash')
        payment_reference = request.POST.get('payment_reference', '').strip()

        if not player_name or not phone:
            return render(request, 'quiz/tournament_register.html', {
                'tournament': tournament,
                'error': 'Antre non w ak nimewo telefon w.',
            })

        if tournament.participant_count >= tournament.max_participants:
            return render(request, 'quiz/tournament_register.html', {
                'tournament': tournament,
                'error': 'Tournoi a plen!',
            })

        reg = TournamentRegistration.objects.create(
            tournament=tournament,
            player_name=player_name,
            phone=phone,
            payment_method=payment_method,
            payment_reference=payment_reference,
        )

        payment = Payment.objects.create(
            player_name=player_name,
            phone=phone,
            amount=tournament.entry_fee,
            method=payment_method,
            reference=payment_reference,
            tournament=tournament,
        )

        session = QuizSession.objects.create(
            player_name=player_name,
            category=tournament.category,
            total_questions=tournament.total_questions,
        )
        request.session['tournament_reg_id'] = reg.id
        request.session['tournament_slug'] = slug
        request.session['quiz_session_id'] = session.session_id

        gateway_redirect = maybe_start_gateway_checkout(request, payment)
        if gateway_redirect:
            return gateway_redirect

        return redirect('tournament_payment_confirmation', slug=slug, reg_id=reg.id)

    return render(request, 'quiz/tournament_register.html', {
        'tournament': tournament,
    })


def tournament_payment_confirmation(request, slug, reg_id):
    tournament = get_object_or_404(Tournament, slug=slug)
    registration = get_object_or_404(TournamentRegistration, id=reg_id, tournament=tournament)
    return render(request, 'quiz/tournament_payment.html', {
        'tournament': tournament,
        'registration': registration,
    })


def moncash_return(request, order_id):
    payment = get_object_or_404(Payment, gateway_order_id=order_id, method='moncash')
    try:
        verify_moncash_payment(payment)
        mark_related_payment_verified(payment)
    except PaymentGatewayError as exc:
        payment.admin_notes = f'MonCash verification failed: {exc}'
        payment.save(update_fields=['admin_notes'])

    if payment.tournament:
        registration = payment.tournament.registrations.filter(
            player_name=payment.player_name,
            phone=payment.phone,
        ).order_by('-registered_at').first()
        if registration:
            return redirect(
                'tournament_payment_confirmation',
                slug=payment.tournament.slug,
                reg_id=registration.id,
            )
        return redirect('tournament_detail', slug=payment.tournament.slug)

    if payment.private_room:
        return redirect('room_play_setup', room_id=payment.private_room.room_id)

    return redirect('home')


def tournament_play(request, slug, session_id):
    tournament = get_object_or_404(Tournament, slug=slug)
    try:
        reg = TournamentRegistration.objects.get(session_id=session_id, tournament=tournament)
    except TournamentRegistration.DoesNotExist:
        return redirect('tournament_detail', slug=slug)

    if reg.score is not None:
        return redirect('tournament_result', slug=slug, reg_id=reg.id)

    questions = Question.objects.all()
    if tournament.category:
        questions = questions.filter(category=tournament.category)
    questions = questions.order_by('?')[:tournament.total_questions]
    question_list = list(questions)
    request.session['tournament_question_ids'] = [q.id for q in question_list]
    request.session['tournament_current_q'] = 0

    if not question_list:
        return redirect('tournament_detail', slug=slug)

    first = question_list[0]
    first_time_limit = question_time_limit(first, tournament.time_per_question)
    tournament_scope = f'tournament_{reg.session_id}'
    mark_question_started(request, tournament_scope, first.id)
    return render(request, 'quiz/tournament_play.html', {
        'tournament': tournament,
        'registration': reg,
        'question': first,
        'question_index': 0,
        'total': len(question_list),
        'max_score': total_possible_points(request.session['tournament_question_ids']),
        'time_limit': first_time_limit,
    })


def tournament_get_question(request, slug, session_id):
    reg = get_object_or_404(TournamentRegistration, session_id=session_id)
    question_ids = request.session.get('tournament_question_ids', [])
    current_q = request.session.get('tournament_current_q', 0)
    if current_q >= len(question_ids) or reg.score is not None:
        return JsonResponse({'done': True, 'redirect': f'/tournoi/{slug}/result/{reg.id}/'})
    question = get_object_or_404(Question, id=question_ids[current_q])
    mark_question_started(request, f'tournament_{reg.session_id}', question.id)
    return JsonResponse({
        'done': False, 'question_index': current_q, 'total': len(question_ids),
        'question': question_payload(question, reg.tournament.time_per_question),
    })


def tournament_submit_answer(request, slug, session_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid'}, status=405)
    tournament = get_object_or_404(Tournament, slug=slug)
    reg = get_object_or_404(TournamentRegistration, session_id=session_id, tournament=tournament)
    if reg.score is not None:
        return JsonResponse({'done': True, 'redirect': f'/tournoi/{slug}/result/{reg.id}/'})

    data = json.loads(request.body)
    question_id = data.get('question_id')
    selected = data.get('answer', '').lower()
    question_ids = request.session.get('tournament_question_ids', [])
    current_q = request.session.get('tournament_current_q', 0)
    question = get_object_or_404(Question, id=question_id)
    is_correct = selected == question.correct_answer
    tournament_scope = f'tournament_{reg.session_id}'
    time_limit = question_time_limit(question, tournament.time_per_question)
    elapsed_seconds = elapsed_for_answer(request, tournament_scope, question.id, time_limit)
    points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)

    if is_correct:
        reg.score = (reg.score or 0) + points_awarded
        reg.save(update_fields=['score'])

    request.session['tournament_current_q'] = current_q + 1
    next_q = current_q + 1

    if next_q >= len(question_ids):
        reg.score = reg.score or 0
        reg.total_questions = total_possible_points(question_ids)
        reg.save()
        update_profile_quiz(reg.player_name, reg.score or 0)
        return JsonResponse({
            **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, reg.score or 0),
            'done': True,
            'redirect': f'/tournoi/{slug}/result/{reg.id}/',
        })

    next_question = get_object_or_404(Question, id=question_ids[next_q])
    mark_question_started(request, tournament_scope, next_question.id)
    return JsonResponse({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, reg.score or 0),
        'done': False,
        'next_question': question_payload(next_question, tournament.time_per_question),
        'question_index': next_q, 'total': len(question_ids),
    })


def tournament_result(request, slug, reg_id):
    tournament = get_object_or_404(Tournament, slug=slug)
    reg = get_object_or_404(TournamentRegistration, id=reg_id, tournament=tournament)
    all_scores = tournament.registrations.filter(payment_verified=True, score__isnull=False).order_by('-score')
    position = 1
    for r in all_scores:
        if r.id == reg.id:
            reg.position = position
            reg.save(update_fields=['position'])
            break
        position += 1

    return render(request, 'quiz/tournament_result.html', {
        'tournament': tournament,
        'registration': reg,
    })


# ── PRIVATE ROOMS ──

def private_room_list(request):
    rooms = PrivateRoom.objects.filter(is_active=True).annotate(player_count=Count('scores'))
    featured = rooms.filter(is_featured=True)[:3]
    return render(request, 'quiz/room_list.html', {'rooms': rooms, 'featured': featured})


def private_room_create(request):
    if request.method == 'POST':
        creator_name = request.POST.get('creator_name', '').strip()
        name = request.POST.get('name', '').strip()
        plan_type = request.POST.get('plan_type', 'ti_konkou')
        category_id = request.POST.get('category', '')
        access_code = request.POST.get('access_code', '').strip()

        if not creator_name or not name:
            return render(request, 'quiz/room_create.html', {
                'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
                'error': 'Antre non w ak non konkou a.',
            })

        plan_config = {
            'ti_konkou': {'price': 50, 'questions': 10, 'participants': 20, 'hours': 24},
            'standard': {'price': 100, 'questions': 20, 'participants': 50, 'hours': 72},
            'pro': {'price': 150, 'questions': 30, 'participants': 100, 'hours': 168},
        }
        config = plan_config.get(plan_type, plan_config['ti_konkou'])

        room = PrivateRoom.objects.create(
            creator_name=creator_name,
            name=name,
            plan_type=plan_type,
            price=config['price'],
            total_questions=config['questions'],
            max_members=config['participants'],
            duration_hours=config['hours'],
            category_id=category_id or None,
            access_code=access_code,
            show_organizer_name=True,
            show_logo=(plan_type == 'pro'),
            show_banner=(plan_type == 'pro'),
            has_sponsor_page=(plan_type == 'pro'),
            allow_export=(plan_type == 'pro'),
        )

        if plan_type != 'ti_konkou':
            request.session['pending_room_id'] = room.room_id
            return redirect('room_addons', room_id=room.room_id)

        request.session['pending_room_id'] = room.room_id
        return redirect('room_addons', room_id=room.room_id)

    return render(request, 'quiz/room_create.html', {
        'categories': Category.objects.annotate(question_count=Count('questions')).filter(question_count__gt=0),
    })


def private_room_addons(request, room_id):
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    addons = ContestAddon.objects.filter(is_active=True)

    if request.method == 'POST':
        selected_addon_ids = request.POST.getlist('addons')
        ContestAddonSelection.objects.filter(room=room).delete()
        for aid in selected_addon_ids:
            addon = get_object_or_404(ContestAddon, id=aid)
            ContestAddonSelection.objects.create(room=room, addon=addon, price_at_purchase=addon.price)
        return redirect('room_payment', room_id=room.room_id)

    selected_ids = ContestAddonSelection.objects.filter(room=room).values_list('addon_id', flat=True)
    return render(request, 'quiz/room_addons.html', {
        'room': room, 'addons': addons, 'selected_ids': list(selected_ids),
    })


def private_room_payment(request, room_id):
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    addons_total = room.addons_total
    grand_total = room.total_paid

    if request.method == 'POST':
        phone = request.POST.get('phone', '').strip()
        payment = Payment.objects.create(
            player_name=room.creator_name,
            phone=phone,
            amount=grand_total,
            method=request.POST.get('payment_method', 'moncash'),
            reference=request.POST.get('payment_reference', ''),
            private_room=room,
        )

        gateway_redirect = maybe_start_gateway_checkout(request, payment)
        if gateway_redirect:
            return gateway_redirect

        return redirect('room_play_setup', room_id=room.room_id)

    return render(request, 'quiz/room_payment.html', {
        'room': room, 'addons_total': addons_total, 'grand_total': grand_total,
    })


def private_room_play_setup(request, room_id):
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    addons = room.addon_selections.select_related('addon').all()
    plan_features = {
        'ti_konkou': {'max': 20, 'q': 10, 'hours': 24, 'color': '#FF6B35'},
        'standard': {'max': 50, 'q': 20, 'hours': 72, 'color': '#B5179E'},
        'pro': {'max': 100, 'q': 30, 'hours': 168, 'color': '#FFD166'},
    }
    return render(request, 'quiz/room_play_setup.html', {
        'room': room, 'addons': addons, 'plan_features': plan_features,
    })


def private_room_play(request, room_id):
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        entered_code = request.POST.get('access_code', '').strip()
        if room.access_code and entered_code != room.access_code:
            return render(request, 'quiz/room_play_setup.html', {
                'room': room, 'error': 'Kòd aksè a pa kòrèk.',
            })
        if not player_name:
            return render(request, 'quiz/room_play_setup.html', {
                'room': room, 'error': 'Antre non w.',
            })

        questions = Question.objects.all()
        if room.category:
            questions = questions.filter(category=room.category)
        questions = questions.order_by('?')[:room.total_questions]
        question_list = list(questions)
        request.session['room_question_ids'] = [q.id for q in question_list]
        request.session['room_current_q'] = 0
        request.session['room_player_name'] = player_name

        if not question_list:
            return render(request, 'quiz/room_play_setup.html', {
                'room': room, 'error': 'Pa gen kesyon.',
            })

        first = question_list[0]
        first_time_limit = question_time_limit(first, 30)
        room_scope = f'room_{room_id}'
        mark_question_started(request, room_scope, first.id)
        return render(request, 'quiz/room_play.html', {
            'room': room, 'player_name': player_name,
            'question': first, 'question_index': 0, 'total': len(question_list),
            'max_score': total_possible_points(request.session['room_question_ids']),
            'time_limit': first_time_limit,
        })

    return redirect('room_play_setup', room_id=room_id)


def room_get_question(request, room_id):
    question_ids = request.session.get('room_question_ids', [])
    current_q = request.session.get('room_current_q', 0)
    if current_q >= len(question_ids):
        return JsonResponse({'done': True, 'redirect': f'/room/{room_id}/result/'})
    question = get_object_or_404(Question, id=question_ids[current_q])
    mark_question_started(request, f'room_{room_id}', question.id)
    return JsonResponse({
        'done': False, 'question_index': current_q, 'total': len(question_ids),
        'question': question_payload(question),
    })


def room_submit_answer(request, room_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid'}, status=405)
    data = json.loads(request.body)
    question_id = data.get('question_id')
    selected = data.get('answer', '').lower()
    question_ids = request.session.get('room_question_ids', [])
    current_q = request.session.get('room_current_q', 0)
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    question = get_object_or_404(Question, id=question_id)
    is_correct = selected == question.correct_answer
    room_scope = f'room_{room_id}'
    time_limit = question_time_limit(question, 30)
    elapsed_seconds = elapsed_for_answer(request, room_scope, question.id, time_limit)
    points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)

    score_key = f'room_score_{room_id}'
    current_score = request.session.get(score_key, 0)
    if is_correct:
        current_score += points_awarded
        request.session[score_key] = current_score

    request.session['room_current_q'] = current_q + 1
    next_q = current_q + 1

    if next_q >= len(question_ids):
        player_name = request.session.get('room_player_name', 'Anonim')
        max_score = total_possible_points(question_ids)
        PrivateRoomScore.objects.create(room=room, player_name=player_name, score=current_score, total_questions=max_score)
        return JsonResponse({
            **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
            'done': True,
            'redirect': f'/room/{room_id}/result/',
        })

    next_question = get_object_or_404(Question, id=question_ids[next_q])
    mark_question_started(request, room_scope, next_question.id)
    return JsonResponse({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
        'done': False,
        'next_question': question_payload(next_question),
        'question_index': next_q, 'total': len(question_ids),
    })


def room_result(request, room_id):
    room = get_object_or_404(PrivateRoom, room_id=room_id)
    player_name = request.session.get('room_player_name', 'Anonim')
    score_key = f'room_score_{room_id}'
    score = request.session.get(score_key, 0)
    question_ids = request.session.get('room_question_ids', [])
    max_score = total_possible_points(question_ids) if question_ids else 0
    top_scores = PrivateRoomScore.objects.filter(room=room).order_by('-score')[:10]
    return render(request, 'quiz/room_result.html', {
        'room': room, 'player_name': player_name,
        'score': score, 'total': max_score,
        'top_scores': top_scores,
    })


# ── PLAYER PROFILE ──

def player_profile(request, player_name):
    profile = get_object_or_404(PlayerProfile, player_name=player_name)
    recent = QuizSession.objects.filter(player_name=player_name, completed=True).order_by('-created_at')[:10]
    tournaments = TournamentRegistration.objects.filter(player_name=player_name).order_by('-registered_at')[:10]
    return render(request, 'quiz/profile.html', {
        'profile': profile, 'recent': recent, 'tournaments': tournaments,
    })


# ── AUTH / KONT ──

def register(request):
    next_url = request.POST.get('next') or request.GET.get('next') or ''

    if request.method == 'POST':
        username = request.POST.get('username', '').strip()
        password = request.POST.get('password', '')
        password2 = request.POST.get('password2', '')
        phone = request.POST.get('phone', '').strip()

        if not username or not password:
            return render(request, 'quiz/register.html', {'error': 'Antre non itilizatè ak modpas.', 'next_url': next_url})
        if password != password2:
            return render(request, 'quiz/register.html', {'error': 'Modpas yo pa konpatib.', 'next_url': next_url})
        if User.objects.filter(username=username).exists():
            return render(request, 'quiz/register.html', {'error': 'Non itilizatè sa a deja egziste.', 'next_url': next_url})

        user = User.objects.create_user(username=username, password=password)
        OrganizerProfile.objects.create(user=user, phone=phone)
        login(request, user)
        if next_url and url_has_allowed_host_and_scheme(next_url, allowed_hosts={request.get_host()}):
            return redirect(next_url)
        return redirect('dashboard')

    return render(request, 'quiz/register.html', {'next_url': next_url})


# ── ÒGANIZATÈ DASHBOARD ──

def get_organizer_profile(user):
    profile, _ = OrganizerProfile.objects.get_or_create(user=user)
    return profile


@login_required
def dashboard(request):
    profile = get_organizer_profile(request.user)
    matches = profile.matches.all().prefetch_related('participants')[:20]
    purchases = profile.credit_purchases.filter(payment_verified=True)
    total_purchased = sum(p.matches_added for p in purchases)
    subscription = profile.active_subscription
    plans = SubscriptionPlan.objects.filter(is_active=True)

    total_matches = profile.matches.count()
    total_participants = 0
    total_finishers = 0
    completed = 0
    for m in matches:
        total_participants += m.approved_count
        total_finishers += m.finishers_count
        if m.status == 'completed':
            completed += 1

    return render(request, 'quiz/dashboard.html', {
        'profile': profile,
        'matches': matches,
        'total_purchased': total_purchased,
        'credits_used': total_purchased - profile.credit_balance,
        'subscription': subscription,
        'plans': plans,
        'total_matches': total_matches,
        'total_participants': total_participants,
        'total_finishers': total_finishers,
        'completed_matches': completed,
    })


# ── ACHTE KREDI ──

@login_required
def buy_credits(request):
    packs = MatchCreditPack.objects.filter(is_active=True)
    if request.method == 'POST':
        pack_id = request.POST.get('pack_id')
        pack = get_object_or_404(MatchCreditPack, id=pack_id, is_active=True)
        method = request.POST.get('payment_method', 'moncash')
        reference = request.POST.get('payment_reference', '')

        profile = get_organizer_profile(request.user)
        CreditPurchase.objects.create(
            organizer=profile,
            pack=pack,
            matches_added=pack.matches_count,
            amount_paid=pack.price,
            method=method,
            reference=reference,
        )
        return redirect('credit_pending')

    return render(request, 'quiz/buy_credits.html', {'packs': packs})


@login_required
def credit_pending(request):
    return render(request, 'quiz/credit_pending.html')


@login_required
def subscribe(request, plan_id):
    plan = get_object_or_404(SubscriptionPlan, id=plan_id, is_active=True)
    profile = get_organizer_profile(request.user)

    if request.method == 'POST':
        months = int(request.POST.get('months', 1))

        from datetime import timedelta
        OrganizerSubscription.objects.create(
            organizer=profile,
            plan=plan,
            start_date=timezone.now(),
            end_date=timezone.now() + timedelta(days=30 * months),
            auto_renew=request.POST.get('auto_renew') == 'on',
        )
        return redirect('subscription_pending')

    services = PlanService.objects.filter(is_active=True)
    return render(request, 'quiz/subscribe.html', {'plan': plan, 'services': services})


@login_required
def subscription_pending(request):
    return render(request, 'quiz/subscription_pending.html')


# ── KREYE MATCH ──

@login_required
def create_match(request):
    profile = get_organizer_profile(request.user)
    sub = profile.active_subscription
    if not sub:
        return redirect('dashboard')
    plan = sub.plan
    if plan.max_matches_per_month > 0:
        monthly_count = profile.matches.filter(created_at__gte=sub.start_date).count()
        if monthly_count >= plan.max_matches_per_month:
            return render(request, 'quiz/dashboard.html', {
                'profile': profile,
                'subscription': sub,
                'error': f'Limit mwa a ({plan.max_matches_per_month} match) depase. Mete ajou abònman w oswa tann mwa pwochen.',
                'matches': profile.matches.all()[:20],
                'total_purchased': 0,
                'credits_used': 0,
                'plans': SubscriptionPlan.objects.filter(is_active=True),
        })
    max_part = plan.max_participants_per_match
    max_q = plan.max_questions_per_match
    cat_ctx = {
        'categories': Category.objects.annotate(q_count=Count('questions')).filter(q_count__gt=0),
        'themes': dict(Match._meta.get_field('theme').choices),
    }

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        category_id = request.POST.get('category', '')
        max_participants = request.POST.get('max_participants', 50)
        scheduled_at_str = request.POST.get('scheduled_at', '')
        total_questions = request.POST.get('total_questions', 10)
        time_per_question = request.POST.get('time_per_question', 30)
        entry_fee = request.POST.get('entry_fee', '0')
        if Decimal(entry_fee or '0') > 0 and profile.credit_balance < 1:
            return redirect('buy_credits')
        first_prize_pct = request.POST.get('first_prize_pct', '50')
        second_prize_pct = request.POST.get('second_prize_pct', '30')
        third_prize_pct = request.POST.get('third_prize_pct', '15')
        platform_fee_pct = Decimal('5')
        access_code = request.POST.get('access_code', '').strip()
        age_limit = request.POST.get('age_limit', '')
        description = request.POST.get('description', '').strip()
        theme = request.POST.get('theme', '')
        rules = request.POST.get('rules', '').strip()
        registration_end_date_str = request.POST.get('registration_end_date', '')
        quiz_duration_minutes = request.POST.get('quiz_duration_minutes', '10')
        results_delay_minutes = request.POST.get('results_delay_minutes', '15')

        if not title:
            return render(request, 'quiz/create_match.html', {**cat_ctx, 'error': 'Antre non match la.'})

        if max_part > 0 and int(max_participants) > max_part:
            return render(request, 'quiz/create_match.html', {
                **cat_ctx, 'error': f'Plan {plan.name} pèmèt jiska {max_part} patisipan sèlman.',
            })
        if max_q > 0 and int(total_questions) > max_q:
            return render(request, 'quiz/create_match.html', {
                **cat_ctx, 'error': f'Plan {plan.name} pèmèt jiska {max_q} kesyon sèlman.',
            })

        first_prize_pct = Decimal(first_prize_pct or '50')
        second_prize_pct = Decimal(second_prize_pct or '30')
        third_prize_pct = Decimal(third_prize_pct or '15')
        total_distribution = first_prize_pct + second_prize_pct + third_prize_pct + platform_fee_pct
        if total_distribution != Decimal('100'):
            return render(request, 'quiz/create_match.html', {
                **cat_ctx,
                'error': 'Distribisyon an dwe fè 100%: 1ye + 2yèm + 3yèm + 5% frais platfòm.',
            })

        try:
            scheduled_at = timezone.datetime.fromisoformat(scheduled_at_str)
        except (ValueError, TypeError):
            scheduled_at = timezone.now() + timedelta(hours=1)

        try:
            reg_end = timezone.datetime.fromisoformat(registration_end_date_str) if registration_end_date_str else None
        except (ValueError, TypeError):
            reg_end = None

        match = Match.objects.create(
            organizer=profile,
            title=title,
            description=description,
            theme=theme,
            rules=rules,
            category_id=category_id or None,
            max_participants=int(max_participants),
            scheduled_at=scheduled_at,
            registration_end_date=reg_end,
            total_questions=int(total_questions),
            quiz_duration_minutes=int(quiz_duration_minutes),
            results_delay_minutes=int(results_delay_minutes),
            time_per_question=int(time_per_question),
            entry_fee=Decimal(entry_fee or '0'),
            age_limit=int(age_limit) if age_limit else None,
            first_prize_pct=first_prize_pct,
            second_prize_pct=second_prize_pct,
            third_prize_pct=third_prize_pct,
            platform_fee_pct=platform_fee_pct,
            access_code=access_code,
            status='pending',
        )

        if match.entry_fee > 0:
            profile.credit_balance -= 1
        profile.total_matches_created += 1
        profile.save()

        return redirect('match_detail', slug=match.slug)

    return render(request, 'quiz/create_match.html', {
        **cat_ctx,
    })


# ── DETAY MATCH / JERE PATISIPAN ──

def match_detail(request, slug):
    match = get_object_or_404(Match.objects.select_related('revenue'), slug=slug)
    now_m = timezone.now()
    if match.results_at and now_m > match.results_at and match.status not in ['completed', 'cancelled', 'expired']:
        finalize_match_results(match, completed_at=now_m)
        match.refresh_from_db()
    if match.status in ['pending', 'ready'] and match.scheduled_at < now_m - timedelta(hours=48):
        match.status = 'expired'
        match.save()
    participants = match.participants.all()
    total_slots = match.max_participants
    filled = participants.filter(status='approved').count()

    return render(request, 'quiz/match_detail.html', {
        'match': match,
        'participants': participants,
        'filled': filled,
        'total_slots': total_slots,
        'now': timezone.now(),
    })


# ── JWEENN MATCH (piblik) ──

def match_list(request):
    from django.utils import timezone
    now = timezone.now()
    matches = Match.objects.filter(status__in=['pending', 'ready'], scheduled_at__gt=now).order_by('scheduled_at')[:20]
    return render(request, 'quiz/match_list.html', {'matches': matches})


def join_match(request, slug):
    match = get_object_or_404(Match, slug=slug)
    now_j = timezone.now()
    if match.results_at and now_j > match.results_at and match.status not in ['completed', 'cancelled', 'expired']:
        finalize_match_results(match, completed_at=now_j)
        match.refresh_from_db()
    if match.status in ['pending', 'ready'] and match.scheduled_at < now_j - timedelta(hours=48):
        match.status = 'expired'
        match.save()

    player_lookup = None
    if request.method == 'POST':
        player_name = request.POST.get('player_name', '').strip()
        action = request.POST.get('action', 'register')

        if action == 'play':
            try:
                p = MatchParticipant.objects.get(match=match, player_name=player_name, status='approved')
                if p.score is not None:
                    return redirect(frontend_url(f'/results/matches/{slug}/{p.token}'))
                return redirect(frontend_url(f'/play/matches/{slug}/{p.token}'))
            except MatchParticipant.DoesNotExist:
                return render(request, 'quiz/join_match.html', {
                    'match': match, 'error': 'Non sa a pa apwouve oswa pa egziste nan match sa a.',
                    'player_lookup': player_name,
                })

        if match.status not in ['pending', 'ready']:
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Match sa a pa aksepte enskripsyon ankò.',
            })
        if match.close_at and timezone.now() > match.close_at:
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Dat enskripsyon an pase. Match la fèmen.',
            })

        email = request.POST.get('email', '').strip()
        phone = request.POST.get('phone', '').strip()
        access_code = request.POST.get('access_code', '').strip()

        if not player_name:
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Antre non w.',
            })
        if match.access_code and access_code != match.access_code:
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Kòd aksè a pa kòrèk.',
            })
        if MatchParticipant.objects.filter(match=match, player_name=player_name).exists():
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Non sa a deja enskri. Tann validasyon admin oswa itilize yon lòt non.',
            })
        if match.approved_count >= match.max_participants:
            return render(request, 'quiz/join_match.html', {
                'match': match, 'error': 'Match la plen!',
            })

        p = MatchParticipant.objects.create(
            match=match,
            player_name=player_name,
            email=email,
            phone=phone,
            status='pending',
        )
        unique_link = frontend_url(f'/matches/{match.slug}/confirmation/{p.token}')
        return render(request, 'quiz/join_match.html', {
            'match': match, 'registered': True, 'player_name': player_name,
            'unique_link': unique_link,
        })

    return render(request, 'quiz/join_match.html', {'match': match, 'player_lookup': player_lookup})


# ── VALIDASYON PATISIPAN ──

@login_required
def approve_participant(request, slug, participant_id):
    match = get_object_or_404(Match, slug=slug, organizer=get_organizer_profile(request.user))
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match)
    participant.status = 'approved'
    participant.save()
    return redirect('match_detail', slug=slug)


@login_required
def reject_participant(request, slug, participant_id):
    match = get_object_or_404(Match, slug=slug, organizer=get_organizer_profile(request.user))
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match)
    participant.status = 'rejected'
    participant.save()
    return redirect('match_detail', slug=slug)


# ── JWE AVÈK TOKEN (lien inik) ──

def play_match_token(request, slug, token):
    participant = get_object_or_404(MatchParticipant, match__slug=slug, token=token)
    if participant.score is not None:
        return redirect(frontend_url(f'/results/matches/{slug}/{token}'))
    if participant.status != 'approved':
        return redirect(frontend_url(f'/matches/{slug}/confirmation/{token}'))
    return redirect(frontend_url(f'/play/matches/{slug}/{token}'))


# ── LANSE MATCH ──

@login_required
def launch_match(request, slug):
    match = get_object_or_404(Match, slug=slug, organizer=get_organizer_profile(request.user))
    if match.approved_count < 1:
        return render(request, 'quiz/match_detail.html', {
            'match': match, 'error': 'Pa gen ase patisipan pou lanse match la.',
        })
    if not match.random_per_player and not match.frozen_question_ids:
        questions = Question.objects.all()
        if match.category:
            questions = questions.filter(category=match.category)
        questions = list(questions.order_by('?')[:match.total_questions])
        match.frozen_question_ids = ','.join(str(q.id) for q in questions)
    match.status = 'in_progress'
    match.launched_at = timezone.now()
    match.save()
    return redirect('match_detail', slug=slug)


# ── JWE MATCH ──

def play_match(request, slug, participant_id):
    match = get_object_or_404(Match, slug=slug, status='in_progress')
    if match.close_at and timezone.now() > match.close_at:
        return render(request, 'quiz/join_match.html', {
            'match': match, 'error': '⏰ Tan an pase! Match la fèmen.',
        })
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match, status='approved')
    if participant.score is not None:
        return redirect('match_result', slug=slug, participant_id=participant_id)
    if not participant.started_at:
        participant.started_at = timezone.now()
        participant.save(update_fields=['started_at'])

    if match.frozen_question_ids:
        ids = [int(x) for x in match.frozen_question_ids.split(',') if x]
        question_list = list(Question.objects.filter(id__in=ids))
        if match.shuffle_questions:
            import random
            random.shuffle(question_list)
    else:
        questions = Question.objects.all()
        if match.category:
            questions = questions.filter(category=match.category)
        questions = questions.order_by('?')[:match.total_questions]
        question_list = list(questions)
    request.session['match_q_ids'] = [q.id for q in question_list]
    request.session['match_current_q'] = 0
    request.session['match_participant_id'] = participant_id

    if not question_list:
        return redirect('match_detail', slug=slug)

    first = question_list[0]
    first_time_limit = question_time_limit(first, match.time_per_question)
    match_scope = f'match_{participant_id}'
    mark_question_started(request, match_scope, first.id)
    return render(request, 'quiz/play_match.html', {
        'match': match, 'participant': participant,
        'question': first, 'question_index': 0, 'total': len(question_list),
        'max_score': total_possible_points(request.session['match_q_ids']),
        'time_limit': first_time_limit,
    })


def match_get_question(request, slug, participant_id):
    question_ids = request.session.get('match_q_ids', [])
    current_q = request.session.get('match_current_q', 0)
    if current_q >= len(question_ids):
        return JsonResponse({'done': True, 'redirect': f'/match/{slug}/rezilta/{participant_id}/'})
    match = get_object_or_404(Match, slug=slug)
    question = get_object_or_404(Question, id=question_ids[current_q])
    mark_question_started(request, f'match_{participant_id}', question.id)
    return JsonResponse({
        'done': False, 'question_index': current_q, 'total': len(question_ids),
        'question': question_payload(question, match.time_per_question),
    })


def match_submit_answer(request, slug, participant_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Invalid'}, status=405)
    data = json.loads(request.body)
    question_id = data.get('question_id')
    selected = data.get('answer', '').lower()
    question_ids = request.session.get('match_q_ids', [])
    current_q = request.session.get('match_current_q', 0)
    match = get_object_or_404(Match, slug=slug)
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match)
    question = get_object_or_404(Question, id=question_id)
    is_correct = selected == question.correct_answer
    match_scope = f'match_{participant_id}'
    time_limit = question_time_limit(question, match.time_per_question)
    elapsed_seconds = elapsed_for_answer(request, match_scope, question.id, time_limit)
    points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)

    score_key = f'match_score_{participant_id}'
    current_score = request.session.get(score_key, 0)
    if is_correct:
        current_score += points_awarded
        request.session[score_key] = current_score

    request.session['match_current_q'] = current_q + 1
    next_q = current_q + 1

    if next_q >= len(question_ids):
        participant.score = current_score
        participant.total_questions = total_possible_points(question_ids)
        participant.played_at = timezone.now()
        if participant.started_at:
            participant.time_taken_seconds = int((participant.played_at - participant.started_at).total_seconds())
        participant.save()
        PlayerProfile.objects.get_or_create(player_name=participant.player_name)
        update_profile_quiz(participant.player_name, current_score)
        return JsonResponse({
            **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
            'done': True,
            'redirect': f'/match/{slug}/rezilta/{participant_id}/',
        })

    next_question = get_object_or_404(Question, id=question_ids[next_q])
    mark_question_started(request, match_scope, next_question.id)
    return JsonResponse({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
        'done': False,
        'next_question': question_payload(next_question, match.time_per_question),
        'question_index': next_q, 'total': len(question_ids),
    })


# ── REZILTA MATCH ──

def match_result(request, slug, participant_id):
    match = get_object_or_404(Match.objects.select_related('revenue'), slug=slug)
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match)

    now_r = timezone.now()
    if match.results_at and now_r < match.results_at:
        return render(request, 'quiz/join_match.html', {
            'match': match,
            'error': f'⏳ Klasman an ap soti nan kèk minit (a {match.results_at.strftime("%H:%M")}). Retounen tann!',
        })

    approved = match.participants.filter(status='approved')
    all_finished = approved.exists() and not approved.filter(score__isnull=True).exists()
    should_finalize = (
        match.status == 'completed'
        or bool(match.results_at and now_r >= match.results_at)
        or (match.status == 'in_progress' and all_finished)
    )

    if should_finalize:
        ranked = finalize_match_results(match, completed_at=now_r)
        match.refresh_from_db()
        participant.refresh_from_db()
    else:
        ranked = list(
            match.participants.filter(status='approved', score__isnull=False)
            .order_by('-score', 'time_taken_seconds', 'played_at', 'registered_at', 'id')
        )
        for i, p in enumerate(ranked, 1):
            if p.position != i:
                p.position = i
                p.save(update_fields=['position'])
    champion = ranked[0] if ranked else None

    return render(request, 'quiz/match_result.html', {
        'match': match,
        'participant': participant,
        'ranked': ranked,
        'champion': champion,
    })


# ── NOTE ÒGANIZATÈ ──

def rate_organizer(request, slug):
    match = get_object_or_404(Match, slug=slug)
    if request.method == 'POST':
        participant_name = request.POST.get('participant_name', '').strip()
        rating = int(request.POST.get('rating', 0))
        comment = request.POST.get('comment', '').strip()

        if not participant_name or rating < 1 or rating > 5:
            return render(request, 'quiz/rate_organizer.html', {
                'match': match, 'error': 'Antre non w ak yon nòt ant 1-5.',
            })

        if OrganizerRating.objects.filter(match=match, participant_name=participant_name).exists():
            return render(request, 'quiz/rate_organizer.html', {
                'match': match, 'error': 'Ou deja note òganizatè sa a.',
            })

        OrganizerRating.objects.create(
            match=match,
            organizer=match.organizer,
            participant_name=participant_name,
            rating=rating,
            comment=comment,
        )

        all_ratings = match.organizer.ratings_received.all()
        match.organizer.average_rating = sum(r.rating for r in all_ratings) / all_ratings.count()
        match.organizer.total_ratings = all_ratings.count()
        match.organizer.save()

        return redirect('match_detail', slug=slug)

    return render(request, 'quiz/rate_organizer.html', {'match': match})


# ── EXPORT CSV ──

@login_required
def export_match_csv(request, slug):
    from django.http import HttpResponse
    import csv

    match = get_object_or_404(Match, slug=slug, organizer=get_organizer_profile(request.user))
    participants = match.participants.filter(status='approved').order_by('-score')

    response = HttpResponse(content_type='text/csv')
    response['Content-Disposition'] = f'attachment; filename="{match.slug}-rezilta.csv"'

    w = csv.writer(response)
    w.writerow(['Poze', 'Non', 'Imèl', 'Telefòn', 'Nòt', 'Total Kesyon', 'Tan', 'Prim', 'Estati'])
    for i, p in enumerate(participants, 1):
        w.writerow([i, p.player_name, p.email, p.phone, p.score or 0, p.total_questions,
                    p.time_formatted, p.prize_won or 0, 'Fini' if p.score is not None else 'Pa fini'])

    return response


# ── IMPORT EXCEL ──

@login_required
def import_participants_excel(request, slug):
    match = get_object_or_404(Match, slug=slug, organizer=get_organizer_profile(request.user))
    imported = []
    errors = []

    if request.method == 'POST' and request.FILES.get('excel_file'):
        try:
            import openpyxl
            wb = openpyxl.load_workbook(request.FILES['excel_file'])
            ws = wb.active
            for row in ws.iter_rows(min_row=2, values_only=True):
                name = str(row[0]).strip() if row[0] else ''
                email = str(row[1]).strip() if len(row) > 1 and row[1] else ''
                phone = str(row[2]).strip() if len(row) > 2 and row[2] else ''
                if not name:
                    continue
                if MatchParticipant.objects.filter(match=match, player_name=name).exists():
                    errors.append(f'"{name}" deja egziste')
                    continue
                p = MatchParticipant.objects.create(
                    match=match, player_name=name, email=email, phone=phone, status='pending',
                )
                link = request.build_absolute_uri(p.unique_play_link)
                imported.append({'name': name, 'email': email, 'phone': phone, 'link': link})
        except Exception as e:
            errors.append(f'Erè: {e}')

    return render(request, 'quiz/import_excel.html', {
        'match': match, 'imported': imported, 'errors': errors,
    })
