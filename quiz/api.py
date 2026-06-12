from datetime import timedelta
from decimal import Decimal
import random

from django.contrib.auth import authenticate
from django.contrib.auth.models import User
from django.conf import settings
from django.core.cache import cache
from django.db import transaction
from django.db.models import Count, F, Max, Q, Sum
from django.shortcuts import get_object_or_404
from django.templatetags.static import static
from django.urls import reverse
from django.utils.dateparse import parse_datetime
from django.utils import timezone
from rest_framework.decorators import api_view
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from rest_framework.decorators import permission_classes
from rest_framework_simplejwt.tokens import RefreshToken

from .models import (
    AdClick,
    AdImpression,
    AdPlacement,
    Answer,
    AIGenerationLog,
    AuditLog,
    Banner,
    CreditPurchase,
    DeviceFingerprint,
    Dispute,
    Category,
    FraudFlag,
    IPLog,
    LedgerEntry,
    LocalAd,
    Match,
    MatchAnswerLog,
    MatchParticipant,
    MatchSession,
    MatchSecurityEvent,
    Notification,
    OrganizerProfile,
    OrganizerPayout,
    OrganizerSubscription,
    Payment,
    PaymentTransaction,
    PlatformFee,
    PlayerProfile,
    PrizeDistribution,
    PrizePool,
    PrivateRoom,
    QuizSession,
    Question,
    RateLimitLog,
    Refund,
    Sponsor,
    SponsorCampaign,
    SubscriptionPlan,
    Tournament,
    TournamentRegistration,
    Wallet,
    WithdrawalRequest,
)
from .views import (
    decorate_home_tournament,
    finalize_match_results,
    question_payload,
    question_points,
    question_time_limit,
    score_response_payload,
    timed_question_score,
    total_possible_points,
    update_profile_quiz,
)


TOURNAMENT_ART = {
    'art-battle': 'img/arena/card-battle-real.png',
    'art-general': 'img/arena/card-general-real.png',
    'art-foot': 'img/arena/card-foot-real.png',
    'art-bible': 'img/arena/card-bible-real.png',
}


def absolute_static_url(request, path):
    return request.build_absolute_uri(static(path))


def client_ip(request):
    forwarded_for = request.META.get('HTTP_X_FORWARDED_FOR')
    if forwarded_for:
        return forwarded_for.split(',')[0].strip()
    return request.META.get('REMOTE_ADDR') or None


def request_user_agent(request):
    return (request.META.get('HTTP_USER_AGENT') or '')[:1000]


def rate_limit_allowed(key, limit, window_seconds):
    current = cache.get(key)
    if current is None:
        cache.set(key, 1, window_seconds)
        return True
    if current >= limit:
        RateLimitLog.objects.create(key=key, scope='api', count=current, blocked=True)
        return False
    try:
        cache.incr(key)
    except ValueError:
        cache.set(key, 1, window_seconds)
    return True


def log_security_event(participant, event_type, request, detail=None):
    event = MatchSecurityEvent.objects.create(
        participant=participant,
        event_type=(event_type or 'unknown')[:60],
        detail=detail if isinstance(detail, dict) else {},
        ip_address=client_ip(request),
        user_agent=request_user_agent(request),
    )
    if event.ip_address:
        IPLog.objects.create(
            participant=participant,
            ip_address=event.ip_address,
            event_type=event.event_type,
        )
    suspicious_events = {
        'visibility_hidden': ('medium', 35),
        'window_blur': ('medium', 30),
        'fullscreen_exit': ('medium', 40),
        'duplicate_answer': ('high', 75),
        'duplicate_answer_integrity': ('high', 85),
        'wrong_question_replay': ('high', 80),
        'rate_limited_answer': ('high', 70),
    }
    if event.event_type in suspicious_events:
        severity, risk_score = suspicious_events[event.event_type]
        FraudFlag.objects.create(
            participant=participant,
            match=participant.match,
            event=event,
            flag_type=event.event_type,
            severity=severity,
            risk_score=risk_score,
            detail=event.detail,
        )
    return event


def decimal_to_float(value):
    if value is None:
        return 0
    return float(value)


def money_label(value):
    value = Decimal(value or 0)
    if value == value.to_integral_value():
        return f'{int(value):,} G'.replace(',', ' ')
    return f'{value:,.2f} G'.replace(',', ' ')


def frontend_url(path):
    base_url = getattr(settings, 'FRONTEND_BASE_URL', 'http://127.0.0.1:3001').rstrip('/')
    normalized_path = path if str(path).startswith('/') else f'/{path}'
    return f'{base_url}{normalized_path}'


def build_default_match_rules(
    total_questions,
    time_per_question,
    quiz_duration_minutes,
    results_delay_minutes,
    entry_fee,
    platform_fee_pct,
):
    if entry_fee > 0:
        payment_rule = (
            f'- Frè antre a se {money_label(entry_fee)}. Platfòm nan valide peman yo '
            f'epi retire {platform_fee_pct}% frais sèvis avan distribisyon prim yo.'
        )
    else:
        payment_rule = '- Match sa a gratis; pa gen frè antre pou jwè yo.'

    return '\n'.join([
        '- Chak jwè dwe itilize menm non li te mete lè li enskri a.',
        f'- Match la gen {total_questions} kesyon, ak {time_per_question} segonn pou chak kesyon.',
        f'- Chak jwè gen {quiz_duration_minutes} minit pou fini quiz la.',
        '- Pi gwo nòt la genyen. Si gen egalite, jwè ki fini pi rapid la pase devan.',
        payment_rule,
        '- Itilizasyon plizyè kont, pataj repons, oswa nenpòt tantativ fwod ka fè jwè a diskalifye.',
        f'- Rezilta yo parèt apeprè {results_delay_minutes} minit apre match la fini.',
    ])


def slug_from_text(value, fallback='ai-kesyon'):
    base = ''.join(ch if ch.isalnum() else '-' for ch in (value or '').lower())
    parts = [part for part in base.split('-') if part]
    return '-'.join(parts)[:60] or fallback


def ai_point_for_difficulty(difficulty, index=0):
    if difficulty == 'fasil':
        return 20
    if difficulty == 'difisil':
        return 50 if index % 3 else 100
    return 30


def ai_time_for_points(points):
    if points >= 100:
        return 60
    if points >= 50:
        return 45
    if points >= 30:
        return 30
    return 20


def generated_question_payload(topic, index, difficulty):
    points = ai_point_for_difficulty(difficulty, index)
    time_limit = ai_time_for_points(points)
    concept = topic.strip() or 'konesans jeneral'
    return {
        'text': f'Kesyon draft #{index + 1} sou "{concept}": ki repons ki pi egzak?',
        'optionA': f'Repons prensipal ki eksplike {concept} avèk presizyon',
        'optionB': f'Yon repons ki sanble ak {concept}, men ki manke presizyon',
        'optionC': 'Yon repons ki twò jeneral pou konte kòm prèv',
        'optionD': 'Yon repons ki pa gen rapò dirèk ak sijè a',
        'correctAnswer': 'a',
        'difficulty': difficulty,
        'points': points,
        'timeLimit': time_limit,
        'explanation': f'Repons A a se draft assistant lan. Verifye epi edite l avan ou lanse match la.',
    }


def generated_question_from_bank(question):
    points = question_points(question)
    return {
        'text': question.text,
        'optionA': question.option_a,
        'optionB': question.option_b,
        'optionC': question.option_c,
        'optionD': question.option_d,
        'correctAnswer': question.correct_answer,
        'difficulty': question.difficulty,
        'points': points,
        'timeLimit': question_time_limit(question),
        'explanation': question.explanation,
    }


def assistant_difficulties(level):
    if level == 'easy':
        return ['fasil']
    if level == 'hard':
        return ['mwayen', 'difisil']
    return ['fasil', 'mwayen', 'difisil']


ASSISTANT_TOPIC_CATEGORY_ALIASES = {
    'ayiti': 'ayiti',
    'bib': 'bible',
    'bible': 'bible',
    'biznis': 'ekonomi',
    'ekonomi': 'ekonomi',
    'foutbol': 'sport',
    'foutbòl': 'sport',
    'football': 'sport',
    'sport': 'sport',
    'jewografi': 'geographie',
    'jeyografi': 'geographie',
    'geographie': 'geographie',
    'kilti-jeneral': 'general',
    'matematik': 'matematik',
    'sekirite-dijital': 'sekerite-dijital',
    'sekerite-dijital': 'sekerite-dijital',
    'syans': 'syans',
    'teknoloji': 'technologie',
    'technologie': 'technologie',
}


def assistant_category_from_topic(topic):
    topic = (topic or '').strip()
    if not topic:
        return None
    topic_slug = slug_from_text(topic)
    alias_slug = ASSISTANT_TOPIC_CATEGORY_ALIASES.get(topic_slug)
    if alias_slug:
        category = Category.objects.filter(slug=alias_slug).first()
        if category:
            return category
    return (
        Category.objects.annotate(question_total=Count('questions'))
        .filter(Q(slug=topic_slug) | Q(slug__icontains=topic_slug) | Q(name__icontains=topic))
        .order_by('-question_total', 'name')
        .first()
    )


def question_assistant_payload(topic, count, level='mixed', category=None):
    safe_count = max(1, min(parse_int(count, 10), 20))
    allowed_difficulties = assistant_difficulties(level)
    bank_queryset = Question.objects.select_related('category').filter(difficulty__in=allowed_difficulties)
    if category:
        bank_queryset = bank_queryset.filter(category=category)

    bank_questions = list(bank_queryset.order_by('-created_at')[:80])
    if len(bank_questions) < safe_count and category:
        extras = list(
            Question.objects.select_related('category')
            .filter(difficulty__in=allowed_difficulties)
            .exclude(id__in=[question.id for question in bank_questions])
            .order_by('-created_at')[:80]
        )
        bank_questions.extend(extras)

    random.shuffle(bank_questions)
    questions = [generated_question_from_bank(question) for question in bank_questions[:safe_count]]

    if len(questions) < safe_count:
        if level == 'easy':
            difficulties = ['fasil'] * (safe_count - len(questions))
        elif level == 'hard':
            difficulties = ['difisil'] * (safe_count - len(questions))
        else:
            pattern = ['fasil', 'mwayen', 'mwayen', 'difisil']
            difficulties = [pattern[index % len(pattern)] for index in range(safe_count - len(questions))]
        base_index = len(questions)
        questions.extend(
            generated_question_payload(topic, base_index + index, difficulties[index])
            for index in range(len(difficulties))
        )

    recommended_time = round(sum(item['timeLimit'] for item in questions) / len(questions))
    return {
        'topic': topic,
        'questions': questions,
        'recommendedTimePerQuestion': recommended_time,
        'recommendedQuizDurationMinutes': max(1, round((sum(item['timeLimit'] for item in questions) + 30) / 60)),
        'totalPoints': sum(item['points'] for item in questions),
        'note': (
            f'Assistant IA lokal: li pran kesyon nan kategori {category.name} an premye, '
            'epi li konplete ak drafts si sa nesesè.'
            if category
            else 'Assistant IA lokal: li pran kesyon bank la an premye, epi li konplete ak drafts si sa nesesè.'
        ),
    }


def parse_int(value, default=0):
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def parse_decimal(value, default='0'):
    try:
        return Decimal(str(value if value not in [None, ''] else default))
    except Exception:
        return Decimal(default)


def parse_api_datetime(value, fallback):
    if not value:
        return fallback
    parsed = parse_datetime(str(value))
    if not parsed:
        try:
            parsed = timezone.datetime.fromisoformat(str(value))
        except (TypeError, ValueError):
            return fallback
    if timezone.is_naive(parsed):
        parsed = timezone.make_aware(parsed, timezone.get_current_timezone())
    return parsed


def category_payload(category):
    if not category:
        return None
    return {
        'id': category.id,
        'name': category.name,
        'slug': category.slug,
        'icon': category.icon,
    }


def sponsor_payload(sponsor, request=None):
    tier_labels = {
        'petit': 'Sponsor ofisyèl',
        'principal': 'Sponsor prensipal',
        'mensuel': 'Patnè mansyèl',
    }
    logo_url = ''
    if sponsor.logo and request:
        logo_url = request.build_absolute_uri(sponsor.logo.url)
    return {
        'id': sponsor.id,
        'name': sponsor.name,
        'tier': sponsor.tier,
        'tierLabel': tier_labels.get(sponsor.tier, 'Sponsor'),
        'website': sponsor.website,
        'logoUrl': logo_url,
    }


def ad_placement_payload(placement, request=None):
    ad = placement.ad
    banner = placement.banner
    title = ad.title if ad else (banner.title if banner else '')
    link = ad.link if ad else (banner.link_url if banner else '')
    image_url = ''
    if ad and ad.image and request:
        image_url = request.build_absolute_uri(ad.image.url)
    elif banner:
        image_url = banner.image_url
    return {
        'id': placement.id,
        'position': placement.position,
        'title': title,
        'description': ad.description if ad else '',
        'advertiser': ad.advertiser if ad else (placement.campaign.sponsor.name if placement.campaign else ''),
        'link': link,
        'imageUrl': image_url,
        'campaign': placement.campaign.title if placement.campaign else '',
    }


def tournament_payload(tournament, request, include_description=True):
    art_path = TOURNAMENT_ART.get(getattr(tournament, 'art_class', ''), 'img/arena/card-battle-real.png')
    data = {
        'id': tournament.id,
        'title': tournament.title,
        'slug': tournament.slug,
        'status': tournament.status,
        'statusLabel': getattr(tournament, 'home_status_label', tournament.get_status_display()),
        'statusClass': getattr(tournament, 'status_class', ''),
        'category': category_payload(tournament.category),
        'organizer': getattr(tournament, 'display_organizer', 'Konesans Arena'),
        'entryFee': decimal_to_float(tournament.entry_fee),
        'entryFeeLabel': money_label(tournament.entry_fee),
        'maxParticipants': tournament.max_participants,
        'participantCount': getattr(tournament, 'verified_participants', tournament.participant_count),
        'dateEvent': tournament.date_event.isoformat(),
        'dateLabel': getattr(tournament, 'date_label', ''),
        'timeLabel': getattr(tournament, 'time_label', ''),
        'startsLabel': getattr(tournament, 'starts_label', ''),
        'totalQuestions': tournament.total_questions,
        'timePerQuestion': tournament.time_per_question,
        'prizes': [
            {'rank': 1, 'label': money_label(tournament.prize_1st), 'amount': decimal_to_float(tournament.prize_1st)},
            {'rank': 2, 'label': money_label(tournament.prize_2nd), 'amount': decimal_to_float(tournament.prize_2nd)},
            {'rank': 3, 'label': money_label(tournament.prize_3rd), 'amount': decimal_to_float(tournament.prize_3rd)},
        ],
        'imageUrl': absolute_static_url(request, art_path),
        'detailUrl': request.build_absolute_uri(reverse('tournament_detail', args=[tournament.slug])),
        'registerUrl': request.build_absolute_uri(reverse('tournament_register', args=[tournament.slug])),
        'actionLabel': getattr(tournament, 'action_label', 'Gade detay'),
    }
    if include_description:
        data['description'] = tournament.description
    return data


def plan_payload(plan, index=0):
    titles = ['Ti Pak', 'Mwayen Pak', 'Gwo Pak']
    icons = ['Rocket', 'Crown', 'Gem']
    if plan.max_questions_per_match == 0:
        question_label = 'Tout opsyon kesyon'
    else:
        question_label = f'Jiska {plan.max_questions_per_match} kesyon'
    support_label = 'Sipò priyorite' if plan.priority_support else ('Sipò rapid' if plan.import_excel else 'Sipò estanda')
    return {
        'id': plan.id,
        'name': plan.name,
        'title': titles[index] if index < len(titles) else plan.name,
        'icon': icons[index] if index < len(icons) else 'Trophy',
        'featured': index == 1,
        'price': decimal_to_float(plan.price_per_month),
        'priceLabel': money_label(plan.price_per_month),
        'maxMatchesPerMonth': plan.max_matches_per_month,
        'maxParticipantsPerMatch': plan.max_participants_per_match,
        'features': [
            f'{plan.max_matches_per_month} match / mwa' if plan.max_matches_per_month else 'Match san limit',
            f'Jiska {plan.max_participants_per_match} patisipan',
            question_label,
            support_label,
        ],
    }


def leaderboard_payload(profile, index):
    return {
        'rank': index + 1,
        'name': profile.player_name,
        'bestScore': profile.best_score,
        'gamesPlayed': profile.games_played,
        'totalEarnings': decimal_to_float(profile.total_earnings),
        'totalEarningsLabel': money_label(profile.total_earnings),
    }


def player_profile_payload(profile, request=None):
    recent_quizzes = QuizSession.objects.filter(
        player_name=profile.player_name,
        completed=True,
    ).order_by('-created_at')[:8]
    tournaments = (
        TournamentRegistration.objects.filter(player_name=profile.player_name)
        .select_related('tournament')
        .order_by('-registered_at')[:8]
    )
    matches = (
        MatchParticipant.objects.filter(player_name=profile.player_name)
        .select_related('match')
        .order_by('-registered_at')[:8]
    )
    return {
        'name': profile.player_name,
        'gamesPlayed': profile.games_played,
        'totalScore': profile.total_score,
        'bestScore': profile.best_score,
        'tournamentsPlayed': profile.tournaments_played,
        'tournamentsWon': profile.tournaments_won,
        'totalEarnings': decimal_to_float(profile.total_earnings),
        'totalEarningsLabel': money_label(profile.total_earnings),
        'createdAt': profile.created_at.isoformat(),
        'lastActive': profile.last_active.isoformat(),
        'recentQuizzes': [
            {
                'id': session.id,
                'score': session.score,
                'totalQuestions': session.total_questions,
                'createdAt': session.created_at.isoformat(),
            }
            for session in recent_quizzes
        ],
        'tournaments': [
            {
                'id': registration.id,
                'title': registration.tournament.title,
                'slug': registration.tournament.slug,
                'status': registration.tournament.status,
                'statusLabel': registration.tournament.get_status_display(),
                'score': registration.score,
                'totalQuestions': registration.tournament.total_questions,
                'registeredAt': registration.registered_at.isoformat(),
                'detailUrl': request.build_absolute_uri(
                    reverse('tournament_detail', args=[registration.tournament.slug])
                ) if request else '',
            }
            for registration in tournaments
            if registration.tournament
        ],
        'matches': [
            {
                'id': participant.id,
                'title': participant.match.title,
                'slug': participant.match.slug,
                'status': participant.match.status,
                'statusLabel': participant.match.get_status_display(),
                'score': participant.score,
                'totalQuestions': participant.total_questions,
                'timeFormatted': participant.time_formatted,
                'prizeWonLabel': money_label(participant.prize_won),
                'registeredAt': participant.registered_at.isoformat(),
                'detailUrl': request.build_absolute_uri(
                    reverse('join_match', args=[participant.match.slug])
                ) if request else '',
            }
            for participant in matches
        ],
    }


def organizer_profile_payload(profile):
    active_subscription = profile.active_subscription
    return {
        'phone': profile.phone,
        'creditBalance': profile.credit_balance,
        'totalMatchesCreated': profile.total_matches_created,
        'averageRating': profile.average_rating,
        'totalRatings': profile.total_ratings,
        'activeSubscription': {
            'plan': active_subscription.plan.name if active_subscription and active_subscription.plan else '',
            'endDate': active_subscription.end_date.isoformat() if active_subscription else '',
        } if active_subscription else None,
    }


def user_payload(user):
    profile, _ = OrganizerProfile.objects.get_or_create(user=user)
    return {
        'id': user.id,
        'username': user.username,
        'email': user.email,
        'firstName': user.first_name,
        'lastName': user.last_name,
        'isStaff': user.is_staff,
        'organizerProfile': organizer_profile_payload(profile),
    }


def staff_denied_response(request):
    if not request.user.is_staff:
        return Response({'detail': 'Aksè rezève pou ekip administrasyon platfòm nan.'}, status=status.HTTP_403_FORBIDDEN)
    return None


def decimal_total(queryset, field):
    return queryset.aggregate(total=Sum(field))['total'] or Decimal('0')


def ceo_stat(label, value, icon='Activity', tone='violet', value_label=None):
    return {
        'label': label,
        'value': decimal_to_float(value) if isinstance(value, Decimal) else value,
        'valueLabel': value_label or (money_label(value) if isinstance(value, Decimal) else str(value)),
        'icon': icon,
        'tone': tone,
    }


def ceo_payment_payload(source, item):
    if source == 'credit_purchase':
        return {
            'source': source,
            'id': item.id,
            'title': f'Kredi match — {item.organizer.user.username}',
            'owner': item.organizer.user.username,
            'amount': decimal_to_float(item.amount_paid),
            'amountLabel': money_label(item.amount_paid),
            'method': item.method,
            'reference': item.reference,
            'status': 'verified' if item.payment_verified else 'pending',
            'statusLabel': 'Verifye' if item.payment_verified else 'Ap tann',
            'createdAt': item.created_at.isoformat(),
            'context': f'{item.matches_added} match ajoute',
        }

    target = item.tournament.title if item.tournament else (item.private_room.name if item.private_room else 'Peman platfòm')
    return {
        'source': source,
        'id': item.id,
        'title': target,
        'owner': item.player_name,
        'amount': decimal_to_float(item.amount),
        'amountLabel': money_label(item.amount),
        'method': item.method,
        'reference': item.reference or item.gateway_transaction_id or item.gateway_order_id,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'createdAt': item.created_at.isoformat(),
        'context': 'Tounwa' if item.tournament else ('Room prive' if item.private_room else 'Peman'),
    }


def ceo_match_payload(match, request=None):
    return {
        **match_payload(match, request),
        'organizer': {
            'username': match.organizer.user.username,
            'email': match.organizer.user.email,
            'phone': match.organizer.phone,
        },
        'fraudFlags': match.fraud_flags.filter(status__in=['open', 'reviewing']).count(),
        'answerLogs': MatchAnswerLog.objects.filter(participant__match=match).count(),
        'securityEvents': MatchSecurityEvent.objects.filter(participant__match=match).count(),
    }


def ceo_organizer_payload(profile):
    active_subscription = profile.active_subscription
    return {
        'id': profile.id,
        'username': profile.user.username,
        'email': profile.user.email,
        'phone': profile.phone,
        'creditBalance': profile.credit_balance,
        'totalMatchesCreated': profile.total_matches_created,
        'matchesCount': profile.matches.count(),
        'activePlan': active_subscription.plan.name if active_subscription and active_subscription.plan else '',
        'createdAt': profile.created_at.isoformat(),
    }


def ceo_fraud_payload(flag):
    participant = flag.participant
    match = flag.match or (participant.match if participant else None)
    return {
        'id': flag.id,
        'type': flag.flag_type,
        'severity': flag.severity,
        'status': flag.status,
        'riskScore': flag.risk_score,
        'playerName': participant.player_name if participant else '',
        'matchTitle': match.title if match else '',
        'matchSlug': match.slug if match else '',
        'createdAt': flag.created_at.isoformat(),
    }


def ceo_sponsor_payload(item):
    return {
        'id': item.id,
        'name': item.name,
        'tier': item.tier,
        'tierLabel': item.get_tier_display(),
        'isActive': item.is_active,
        'amountPaid': decimal_to_float(item.amount_paid),
        'amountPaidLabel': money_label(item.amount_paid),
        'createdAt': item.created_at.isoformat(),
    }


def ceo_plan_payload(plan):
    return {
        'id': plan.id,
        'name': plan.name,
        'priceLabel': money_label(plan.price_per_month),
        'isActive': plan.is_active,
        'maxMatchesPerMonth': plan.max_matches_per_month,
        'maxParticipantsPerMatch': plan.max_participants_per_match,
        'maxQuestionsPerMatch': plan.max_questions_per_match,
    }


def ceo_audit_payload(log):
    return {
        'id': log.id,
        'actor': log.actor.username if log.actor else 'system',
        'action': log.action,
        'targetType': log.target_type,
        'targetId': log.target_id,
        'createdAt': log.created_at.isoformat(),
    }


def ceo_transaction_payload(item):
    owner = (
        item.user.username if item.user else
        (item.organizer.user.username if item.organizer and item.organizer.user else
         (item.player_profile.player_name if item.player_profile else '—'))
    )
    target = item.match.title if item.match else (item.tournament.title if item.tournament else 'Platform')
    return {
        'id': item.id,
        'type': item.transaction_type,
        'typeLabel': item.get_transaction_type_display(),
        'provider': item.provider,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'owner': owner,
        'target': target,
        'amount': decimal_to_float(item.amount),
        'amountLabel': money_label(item.amount),
        'feeAmount': decimal_to_float(item.fee_amount),
        'feeAmountLabel': money_label(item.fee_amount),
        'reference': item.provider_reference or item.provider_order_id,
        'createdAt': item.created_at.isoformat(),
        'updatedAt': item.updated_at.isoformat(),
    }


def ceo_wallet_payload(wallet):
    owner = (
        wallet.user.username if wallet.user else
        (wallet.organizer.user.username if wallet.organizer and wallet.organizer.user else
         (wallet.player_profile.player_name if wallet.player_profile else '—'))
    )
    owner_type = 'user' if wallet.user else ('organizer' if wallet.organizer else ('player' if wallet.player_profile else 'system'))
    return {
        'id': wallet.id,
        'owner': owner,
        'ownerType': owner_type,
        'status': wallet.status,
        'statusLabel': wallet.get_status_display(),
        'balance': decimal_to_float(wallet.balance),
        'balanceLabel': money_label(wallet.balance),
        'currency': wallet.currency,
        'updatedAt': wallet.updated_at.isoformat(),
    }


def ceo_withdrawal_payload(item):
    wallet = item.wallet
    owner = (
        wallet.user.username if wallet.user else
        (wallet.organizer.user.username if wallet.organizer and wallet.organizer.user else
         (wallet.player_profile.player_name if wallet.player_profile else '—'))
    )
    return {
        'id': item.id,
        'owner': owner,
        'amount': decimal_to_float(item.amount),
        'amountLabel': money_label(item.amount),
        'method': item.method,
        'destination': item.destination,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'reference': item.reference,
        'createdAt': item.created_at.isoformat(),
        'processedAt': item.processed_at.isoformat() if item.processed_at else '',
    }


def ceo_refund_payload(item):
    owner = item.payment.player_name if item.payment else '—'
    return {
        'id': item.id,
        'owner': owner,
        'amount': decimal_to_float(item.amount),
        'amountLabel': money_label(item.amount),
        'reason': item.reason,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'reference': item.reference,
        'createdAt': item.created_at.isoformat(),
        'processedAt': item.processed_at.isoformat() if item.processed_at else '',
    }


def ceo_dispute_payload(item):
    target = item.match.title if item.match else (item.tournament.title if item.tournament else 'Platform')
    return {
        'id': item.id,
        'title': item.title,
        'user': item.user.username if item.user else '—',
        'target': target,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'createdAt': item.created_at.isoformat(),
        'resolvedAt': item.resolved_at.isoformat() if item.resolved_at else '',
    }


def ceo_tournament_payload(item):
    return {
        'id': item.id,
        'title': item.title,
        'slug': item.slug,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'entryFeeLabel': money_label(item.entry_fee),
        'participants': item.registrations.filter(payment_verified=True).count(),
        'maxParticipants': item.max_participants,
        'totalPrizesLabel': money_label(item.prize_1st + item.prize_2nd + item.prize_3rd),
        'dateEvent': item.date_event.isoformat(),
        'sponsors': item.sponsors.count(),
    }


def ceo_room_payload(item):
    return {
        'id': item.id,
        'name': item.name,
        'slug': item.slug,
        'creator': item.creator_name,
        'planType': item.plan_type,
        'planLabel': item.get_plan_type_display(),
        'priceLabel': money_label(item.price),
        'participantFeeLabel': money_label(item.participant_fee or Decimal('0')),
        'scores': item.scores.count(),
        'maxMembers': item.max_members,
        'isActive': item.is_active,
        'isExpired': item.is_expired,
        'createdAt': item.created_at.isoformat(),
    }


def ceo_ai_payload(item):
    return {
        'id': item.id,
        'user': item.user.username if item.user else 'system',
        'organizer': item.organizer.user.username if item.organizer and item.organizer.user else '',
        'matchTitle': item.match.title if item.match else '',
        'topic': item.topic,
        'modelName': item.model_name,
        'tokensUsed': item.tokens_used,
        'createdAt': item.created_at.isoformat(),
    }


def ceo_security_event_payload(item):
    participant = item.participant
    match = participant.match if participant else None
    return {
        'id': item.id,
        'eventType': item.event_type,
        'playerName': participant.player_name if participant else '',
        'matchTitle': match.title if match else '',
        'matchSlug': match.slug if match else '',
        'ipAddress': item.ip_address or '',
        'createdAt': item.created_at.isoformat(),
    }


def ceo_notification_payload(item):
    owner = (
        item.user.username if item.user else
        (item.organizer.user.username if item.organizer and item.organizer.user else
         (item.player_profile.player_name if item.player_profile else '—'))
    )
    return {
        'id': item.id,
        'owner': owner,
        'title': item.title,
        'channel': item.channel,
        'status': item.status,
        'statusLabel': item.get_status_display(),
        'createdAt': item.created_at.isoformat(),
        'sentAt': item.sent_at.isoformat() if item.sent_at else '',
    }


def auth_payload(user):
    refresh = RefreshToken.for_user(user)
    return {
        'access': str(refresh.access_token),
        'refresh': str(refresh),
        'user': user_payload(user),
    }


def subscription_payload(subscription):
    if not subscription or not subscription.plan:
        return None
    plan = subscription.plan
    return {
        'id': subscription.id,
        'planName': plan.name,
        'planPriceLabel': money_label(plan.price_per_month),
        'startDate': subscription.start_date.isoformat(),
        'endDate': subscription.end_date.isoformat(),
        'autoRenew': subscription.auto_renew,
        'maxMatchesPerMonth': plan.max_matches_per_month,
        'maxParticipantsPerMatch': plan.max_participants_per_match,
        'maxQuestionsPerMatch': plan.max_questions_per_match,
    }


def champion_payload(participant):
    if not participant:
        return None
    return {
        'name': participant.player_name,
        'score': participant.score,
        'totalQuestions': participant.total_questions,
        'timeTakenSeconds': participant.time_taken_seconds,
        'timeFormatted': participant.time_formatted,
        'prizeWonLabel': money_label(participant.prize_won or 0),
    }


def match_payload(match, request):
    return {
        'id': match.id,
        'title': match.title,
        'slug': match.slug,
        'description': match.description,
        'status': match.status,
        'statusLabel': match.get_status_display(),
        'category': category_payload(match.category),
        'theme': match.theme,
        'isTraining': match.is_training,
        'entryFee': decimal_to_float(match.entry_fee),
        'entryFeeLabel': money_label(match.entry_fee),
        'maxParticipants': match.max_participants,
        'approvedCount': match.approved_count,
        'pendingCount': match.pending_count,
        'finishersCount': match.finishers_count,
        'totalQuestions': match.total_questions,
        'timePerQuestion': match.time_per_question,
        'scheduledAt': match.scheduled_at.isoformat(),
        'closeAt': match.close_at.isoformat() if match.close_at else '',
        'resultsAt': match.results_at.isoformat() if match.results_at else '',
        'createdAt': match.created_at.isoformat(),
        'totalPrizePool': decimal_to_float(match.total_prize_pool),
        'totalPrizePoolLabel': money_label(match.total_prize_pool),
        'platformFeeLabel': money_label(match.platform_fee),
        'champion': champion_payload(match.champion),
        'detailUrl': request.build_absolute_uri(reverse('match_detail', args=[match.slug])),
        'joinUrl': request.build_absolute_uri(reverse('join_match', args=[match.slug])),
        'importUrl': request.build_absolute_uri(reverse('import_participants_excel', args=[match.slug])),
    }


def participant_payload(participant, request):
    play_url = frontend_url(f'/play/matches/{participant.match.slug}/{participant.token}')
    result_url = frontend_url(f'/results/matches/{participant.match.slug}/{participant.token}')
    confirmation_url = frontend_url(f'/matches/{participant.match.slug}/confirmation/{participant.token}')
    return {
        'id': participant.id,
        'playerName': participant.player_name,
        'email': participant.email,
        'phone': participant.phone,
        'status': participant.status,
        'statusLabel': participant.get_status_display(),
        'score': participant.score,
        'totalQuestions': participant.total_questions,
        'timeTakenSeconds': participant.time_taken_seconds,
        'timeFormatted': participant.time_formatted,
        'position': participant.position,
        'prizeWon': decimal_to_float(participant.prize_won),
        'prizeWonLabel': money_label(participant.prize_won or 0),
        'registeredAt': participant.registered_at.isoformat(),
        'startedAt': participant.started_at.isoformat() if participant.started_at else '',
        'playedAt': participant.played_at.isoformat() if participant.played_at else '',
        'playUrl': play_url,
        'resultUrl': result_url,
        'confirmationUrl': confirmation_url,
    }


def match_prize_payload(match):
    return {
        'totalPrizePool': decimal_to_float(match.total_prize_pool),
        'totalPrizePoolLabel': money_label(match.total_prize_pool),
        'platformFee': decimal_to_float(match.platform_fee),
        'platformFeeLabel': money_label(match.platform_fee),
        'organizerShare': decimal_to_float(match.organizer_share),
        'organizerShareLabel': money_label(match.organizer_share),
        'distribution': [
            {
                'rank': 1,
                'percent': decimal_to_float(match.first_prize_pct),
                'amount': decimal_to_float(match.first_prize),
                'label': money_label(match.first_prize),
            },
            {
                'rank': 2,
                'percent': decimal_to_float(match.second_prize_pct),
                'amount': decimal_to_float(match.second_prize),
                'label': money_label(match.second_prize),
            },
            {
                'rank': 3,
                'percent': decimal_to_float(match.third_prize_pct),
                'amount': decimal_to_float(match.third_prize),
                'label': money_label(match.third_prize),
            },
        ],
    }


def sync_match_status(match):
    now = timezone.now()
    approved = match.participants.filter(status='approved')
    all_finished = approved.exists() and not approved.filter(score__isnull=True).exists()
    should_finalize = (
        match.status == 'completed'
        or (match.results_at and now >= match.results_at and match.status not in ['cancelled', 'expired'])
        or (match.status == 'in_progress' and all_finished)
    )
    if should_finalize:
        finalize_match_results(match, completed_at=now)
        match.refresh_from_db()
    elif match.status in ['pending', 'ready'] and match.scheduled_at < now - timedelta(hours=48):
        match.status = 'expired'
        match.save(update_fields=['status', 'updated_at'])
    return match


def match_manage_payload(match, request):
    participants = list(match.participants.order_by('status', '-score', 'time_taken_seconds', 'registered_at'))
    return {
        'match': {
            **match_payload(match, request),
            'rules': match.rules,
            'ageLimit': match.age_limit,
            'registrationEndDate': match.registration_end_date.isoformat() if match.registration_end_date else '',
            'quizDurationMinutes': match.quiz_duration_minutes,
            'resultsDelayMinutes': match.results_delay_minutes,
            'firstPrizePct': decimal_to_float(match.first_prize_pct),
            'secondPrizePct': decimal_to_float(match.second_prize_pct),
            'thirdPrizePct': decimal_to_float(match.third_prize_pct),
            'platformFeePct': decimal_to_float(match.platform_fee_pct),
            'accessCode': match.access_code,
            'organizer': {
                'username': match.organizer.user.username,
                'averageRating': match.organizer.average_rating,
                'totalRatings': match.organizer.total_ratings,
            },
            'prizes': match_prize_payload(match),
        },
        'participants': [participant_payload(participant, request) for participant in participants],
        'actions': {
            'joinUrl': request.build_absolute_uri(reverse('join_match', args=[match.slug])),
            'launchUrl': request.build_absolute_uri(reverse('launch_match', args=[match.slug])),
            'exportUrl': request.build_absolute_uri(reverse('export_match_csv', args=[match.slug])),
            'importUrl': request.build_absolute_uri(reverse('import_participants_excel', args=[match.slug])),
        },
    }


def public_match_payload(match, request):
    now = timezone.now()
    can_register = match.status in ['pending', 'ready'] and (not match.close_at or now <= match.close_at)
    return {
        'match': {
            **match_payload(match, request),
            'rules': match.rules,
            'ageLimit': match.age_limit,
            'quizDurationMinutes': match.quiz_duration_minutes,
            'resultsDelayMinutes': match.results_delay_minutes,
            'hasAccessCode': bool(match.access_code),
            'organizer': {
                'username': match.organizer.user.username,
                'averageRating': match.organizer.average_rating,
                'totalRatings': match.organizer.total_ratings,
            },
            'prizes': match_prize_payload(match),
        },
        'canRegister': can_register,
        'canPlay': match.status == 'in_progress',
        'registrationClosed': bool(match.close_at and now > match.close_at),
        'serverNow': now.isoformat(),
    }


def parse_question_id_list(raw_value):
    ids = []
    for value in str(raw_value or '').split(','):
        try:
            ids.append(int(value))
        except (TypeError, ValueError):
            continue
    return ids


def ordered_questions(question_ids):
    questions_by_id = {
        question.id: question
        for question in Question.objects.filter(id__in=question_ids)
    }
    return [questions_by_id[question_id] for question_id in question_ids if question_id in questions_by_id]


def practice_question_ids(session):
    return parse_question_id_list(session.question_ids)


def current_question_for_practice(session):
    question_ids = practice_question_ids(session)
    index = session.current_question_index
    if index < 0 or index >= len(question_ids):
        return None, question_ids
    questions_by_id = {
        question.id: question
        for question in Question.objects.filter(id__in=[question_ids[index]])
    }
    return questions_by_id.get(question_ids[index]), question_ids


def practice_session_payload(session, request=None):
    current_question, question_ids = current_question_for_practice(session)
    payload = {
        'sessionId': session.session_id,
        'playerName': session.player_name,
        'category': category_payload(session.category),
        'status': 'completed' if session.completed else 'active',
        'score': session.score,
        'questionIndex': session.current_question_index,
        'total': len(question_ids),
        'maxScore': total_possible_points(question_ids) if question_ids else session.total_questions,
        'createdAt': session.created_at.isoformat(),
        'official': False,
        'countsForLeaderboard': False,
        'note': '10 kesyon pratik pou teste nivo w.',
    }
    if current_question and not session.completed:
        payload['question'] = question_payload(current_question)
    return payload


def practice_history_payload(session):
    question_ids = practice_question_ids(session)
    max_score = total_possible_points(question_ids) if question_ids else session.total_questions
    return {
        'sessionId': session.session_id,
        'score': session.score,
        'maxScore': max_score,
        'total': len(question_ids) or 10,
        'category': category_payload(session.category),
        'createdAt': session.created_at.isoformat(),
    }


def select_questions_for_player(match):
    frozen_ids = parse_question_id_list(match.frozen_question_ids)
    if frozen_ids:
        questions = ordered_questions(frozen_ids)
        if match.shuffle_questions:
            random.shuffle(questions)
        return questions

    queryset = Question.objects.all()
    if match.category:
        queryset = queryset.filter(category=match.category)
    questions = list(queryset.order_by('?')[:match.total_questions])
    if questions and not match.random_per_player:
        match.frozen_question_ids = ','.join(str(question.id) for question in questions)
        match.save(update_fields=['frozen_question_ids', 'updated_at'])
    return questions


def participant_question_ids(participant):
    return parse_question_id_list(participant.question_ids)


def current_question_for_participant(participant):
    question_ids = participant_question_ids(participant)
    index = participant.current_question_index
    if index < 0 or index >= len(question_ids):
        return None, question_ids
    questions_by_id = {
        question.id: question
        for question in Question.objects.filter(id__in=[question_ids[index]])
    }
    return questions_by_id.get(question_ids[index]), question_ids


def player_match_state_payload(match, participant, request):
    current_question, question_ids = current_question_for_participant(participant)
    state = {
        'status': 'completed' if participant.score is not None else participant.status,
        'questionIndex': participant.current_question_index,
        'total': len(question_ids),
        'maxScore': total_possible_points(question_ids) if question_ids else 0,
        'score': participant.score if participant.score is not None else participant.current_score,
        'resultUrl': frontend_url(f'/results/matches/{match.slug}/{participant.token}'),
        'playUrl': frontend_url(f'/play/matches/{match.slug}/{participant.token}'),
        'canPlay': participant.status == 'approved' and match.status == 'in_progress' and participant.score is None,
    }
    if current_question and participant.score is None:
        state['question'] = question_payload(current_question, match.time_per_question)
    return state


def player_match_payload(match, participant, request):
    sync_match_status(match)
    participant.refresh_from_db()
    return {
        **public_match_payload(match, request),
        'participant': participant_payload(participant, request),
        'state': player_match_state_payload(match, participant, request),
    }


def result_participant_payload(participant, request, fallback_position=None):
    data = participant_payload(participant, request)
    if not data['position'] and fallback_position:
        data['position'] = fallback_position
    return data


def player_result_payload(match, participant, request):
    now = timezone.now()
    sync_match_status(match)
    match.refresh_from_db()
    participant.refresh_from_db()

    ranked = list(
        match.participants.filter(status='approved', score__isnull=False)
        .order_by('-score', 'time_taken_seconds', 'played_at', 'registered_at', 'id')[:10]
    )
    results_released = match.status == 'completed' or bool(match.results_at and now >= match.results_at)
    champion = ranked[0] if ranked else None

    return {
        **public_match_payload(match, request),
        'participant': participant_payload(participant, request),
        'ranking': [
            result_participant_payload(ranked_participant, request, index + 1)
            for index, ranked_participant in enumerate(ranked)
        ],
        'champion': result_participant_payload(champion, request, 1) if champion else None,
        'resultsReleased': results_released,
        'finalAt': match.results_at.isoformat() if match.results_at else '',
        'message': (
            'Classement final la pibliye.'
            if results_released
            else 'Score ou anrejistre. Classement final la ap pibliye apre lè rezilta a.'
        ),
    }


def credit_purchase_payload(purchase):
    return {
        'id': purchase.id,
        'packName': purchase.pack.name if purchase.pack else '',
        'matchesAdded': purchase.matches_added,
        'amountPaid': decimal_to_float(purchase.amount_paid),
        'amountPaidLabel': money_label(purchase.amount_paid),
        'method': purchase.method,
        'reference': purchase.reference,
        'paymentVerified': purchase.payment_verified,
        'createdAt': purchase.created_at.isoformat(),
    }


def dashboard_action_payload(request):
    return {
        'createMatchUrl': request.build_absolute_uri(reverse('create_match')),
        'buyCreditsUrl': request.build_absolute_uri(reverse('buy_credits')),
        'dashboardUrl': request.build_absolute_uri(reverse('dashboard')),
        'loginUrl': request.build_absolute_uri(reverse('login')),
    }


def create_match_options_payload(profile):
    subscription = profile.active_subscription
    plan = subscription.plan if subscription else None
    monthly_count = (
        profile.matches.filter(created_at__gte=subscription.start_date).count()
        if subscription and plan
        else 0
    )
    categories = (
        Category.objects.annotate(questionCount=Count('questions'))
        .filter(questionCount__gt=0)
        .order_by('name')
    )
    return {
        'canCreate': bool(subscription and plan),
        'reason': '' if subscription and plan else 'Ou bezwen yon abònman aktif pou kreye konkou.',
        'creditBalance': profile.credit_balance,
        'monthlyMatches': monthly_count,
        'subscription': subscription_payload(subscription),
        'limits': {
            'maxMatchesPerMonth': plan.max_matches_per_month if plan else 0,
            'maxParticipantsPerMatch': plan.max_participants_per_match if plan else 0,
            'maxQuestionsPerMatch': plan.max_questions_per_match if plan else 0,
            'platformFeePct': 5,
        },
        'categories': [
            {
                **category_payload(category),
                'questionCount': category.questionCount,
            }
            for category in categories
        ],
        'themes': [
            {'value': value, 'label': label}
            for value, label in Match._meta.get_field('theme').choices
        ],
        'defaults': {
            'maxParticipants': min(50, plan.max_participants_per_match) if plan and plan.max_participants_per_match else 50,
            'totalQuestions': min(10, plan.max_questions_per_match) if plan and plan.max_questions_per_match else 10,
            'timePerQuestion': 30,
            'quizDurationMinutes': 10,
            'resultsDelayMinutes': 15,
            'entryFee': 0,
            'firstPrizePct': 50,
            'secondPrizePct': 30,
            'thirdPrizePct': 15,
            'platformFeePct': 5,
        },
    }


def homepage_tournaments():
    now = timezone.now()
    candidates = list(
        Tournament.objects.filter(status__in=['open', 'upcoming', 'in_progress', 'completed'])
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
    tournaments = sorted(
        candidates,
        key=lambda item: (status_order.get(item.status, 9), item.date_event),
    )[:4]
    for index, tournament in enumerate(tournaments):
        decorate_home_tournament(tournament, index, now)
    return tournaments


def homepage_stats(tournaments):
    total_tournament_prizes = TournamentRegistration.objects.filter(
        prize_won__isnull=False
    ).aggregate(total=Sum('prize_won'))['total'] or Decimal('0')
    total_match_prizes = MatchParticipant.objects.filter(
        prize_won__isnull=False
    ).aggregate(total=Sum('prize_won'))['total'] or Decimal('0')
    active_tournament_prizes = sum(
        tournament.prize_1st + tournament.prize_2nd + tournament.prize_3rd
        for tournament in tournaments
    )
    total_prizes = total_tournament_prizes + total_match_prizes + active_tournament_prizes
    active_players = PlayerProfile.objects.count() + MatchParticipant.objects.values('player_name').distinct().count()
    total_contests = Tournament.objects.exclude(status='cancelled').count() + Match.objects.count()
    return [
        {'label': 'Jwè aktif', 'value': active_players, 'valueLabel': f'{active_players:,}'.replace(',', ' '), 'icon': 'Users'},
        {'label': 'Konkou kreye', 'value': total_contests, 'valueLabel': f'{total_contests:,}'.replace(',', ' '), 'icon': 'Trophy'},
        {'label': 'Prim disponib', 'value': decimal_to_float(total_prizes), 'valueLabel': money_label(total_prizes), 'icon': 'Banknote'},
        {'label': 'Transparan', 'value': 100, 'valueLabel': '100%', 'icon': 'ShieldCheck'},
        {'label': 'Sipò disponib', 'value': 24, 'valueLabel': '24/7', 'icon': 'Headphones'},
    ]


@api_view(['GET'])
def health(request):
    return Response({'status': 'ok', 'service': 'konesans-arena-api'})


@api_view(['POST'])
def register(request):
    username = (request.data.get('username') or '').strip()
    email = (request.data.get('email') or '').strip()
    phone = (request.data.get('phone') or '').strip()
    password = request.data.get('password') or ''
    password2 = request.data.get('password2') or ''

    if not username or not password:
        return Response(
            {'detail': 'Antre non itilizatè ak modpas.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if len(password) < 6:
        return Response(
            {'detail': 'Modpas la dwe genyen omwen 6 karaktè.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if password != password2:
        return Response(
            {'detail': 'Modpas yo pa menm.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if User.objects.filter(username__iexact=username).exists():
        return Response(
            {'detail': 'Non itilizatè sa a deja egziste.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    with transaction.atomic():
        user = User.objects.create_user(
            username=username,
            email=email,
            password=password,
        )
        OrganizerProfile.objects.create(user=user, phone=phone)

    return Response(auth_payload(user), status=status.HTTP_201_CREATED)


@api_view(['POST'])
def login(request):
    username = (request.data.get('username') or '').strip()
    password = request.data.get('password') or ''
    user = authenticate(request, username=username, password=password)

    if user is None:
        return Response(
            {'detail': 'Non itilizatè oswa modpas la pa bon.'},
            status=status.HTTP_401_UNAUTHORIZED,
        )

    if not user.is_active:
        return Response(
            {'detail': 'Kont sa a pa aktif.'},
            status=status.HTTP_403_FORBIDDEN,
        )

    return Response(auth_payload(user))


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def me(request):
    return Response({'user': user_payload(request.user)})


@api_view(['POST'])
def logout(request):
    refresh_token = request.data.get('refresh')
    if not refresh_token:
        return Response({'detail': 'Dekonekte.'}, status=status.HTTP_200_OK)

    try:
        RefreshToken(refresh_token).blacklist()
    except Exception:
        return Response({'detail': 'Token an deja ekspire oswa pa valid.'}, status=status.HTTP_400_BAD_REQUEST)

    return Response({'detail': 'Dekonekte.'}, status=status.HTTP_200_OK)


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def ceo_dashboard(request):
    denied = staff_denied_response(request)
    if denied:
        return denied

    now = timezone.now()
    today = timezone.localdate()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    verified_payments_total = decimal_total(Payment.objects.filter(status='verified'), 'amount')
    verified_credit_total = decimal_total(CreditPurchase.objects.filter(payment_verified=True), 'amount_paid')
    platform_fees_total = decimal_total(PlatformFee.objects.all(), 'amount')
    prize_distributed_total = decimal_total(
        PrizeDistribution.objects.filter(status__in=['approved', 'paid']),
        'amount',
    )
    pending_payments_count = (
        Payment.objects.filter(status='pending').count()
        + CreditPurchase.objects.filter(payment_verified=False).count()
    )

    pending_payment_items = [
        ceo_payment_payload('payment', payment)
        for payment in Payment.objects.select_related('tournament', 'private_room')
        .filter(status='pending')
        .order_by('-created_at')[:8]
    ]
    pending_payment_items += [
        ceo_payment_payload('credit_purchase', purchase)
        for purchase in CreditPurchase.objects.select_related('organizer__user', 'pack')
        .filter(payment_verified=False)
        .order_by('-created_at')[:8]
    ]
    pending_payment_items = sorted(pending_payment_items, key=lambda item: item['createdAt'], reverse=True)[:10]

    recent_matches = list(
        Match.objects.select_related('organizer__user', 'category')
        .prefetch_related('participants')
        .order_by('-created_at')[:10]
    )
    active_matches = Match.objects.filter(status__in=['pending', 'ready', 'in_progress'])
    completed_matches = Match.objects.filter(status='completed')
    organizers = list(
        OrganizerProfile.objects.select_related('user')
        .order_by('-created_at')[:8]
    )
    top_organizers = sorted(
        list(OrganizerProfile.objects.select_related('user')[:50]),
        key=lambda profile: profile.matches.count(),
        reverse=True,
    )[:8]
    active_subscriptions = OrganizerSubscription.objects.filter(payment_verified=True, end_date__gt=now)
    categories = list(
        Category.objects.annotate(question_count=Count('questions'))
        .order_by('name')[:16]
    )
    open_flags = FraudFlag.objects.filter(status__in=['open', 'reviewing'])
    recent_flags = list(
        open_flags.select_related('participant__match', 'match')
        .order_by('-created_at')[:8]
    )
    sponsors = list(Sponsor.objects.order_by('-is_active', '-amount_paid')[:8])
    recent_audit = list(AuditLog.objects.select_related('actor').order_by('-created_at')[:12])
    recent_transactions = list(
        PaymentTransaction.objects.select_related(
            'user',
            'organizer__user',
            'player_profile',
            'match',
            'tournament',
        ).order_by('-created_at')[:12]
    )
    recent_wallets = list(
        Wallet.objects.select_related('user', 'organizer__user', 'player_profile')
        .order_by('-updated_at')[:10]
    )
    recent_withdrawals = list(
        WithdrawalRequest.objects.select_related(
            'wallet__user',
            'wallet__organizer__user',
            'wallet__player_profile',
        ).order_by('-created_at')[:10]
    )
    recent_refunds = list(
        Refund.objects.select_related('payment', 'transaction')
        .order_by('-created_at')[:10]
    )
    recent_disputes = list(
        Dispute.objects.select_related('user', 'match', 'tournament')
        .order_by('-created_at')[:10]
    )
    recent_tournaments = list(
        Tournament.objects.prefetch_related('sponsors')
        .order_by('-date_event')[:10]
    )
    recent_rooms = list(
        PrivateRoom.objects.prefetch_related('scores')
        .order_by('-created_at')[:10]
    )
    recent_ai = list(
        AIGenerationLog.objects.select_related('user', 'organizer__user', 'match')
        .order_by('-created_at')[:10]
    )
    recent_security_events = list(
        MatchSecurityEvent.objects.select_related('participant__match')
        .order_by('-created_at')[:12]
    )

    total_transaction_amount = decimal_total(PaymentTransaction.objects.all(), 'amount')
    verified_transaction_amount = decimal_total(PaymentTransaction.objects.filter(status='verified'), 'amount')
    pending_transaction_amount = decimal_total(
        PaymentTransaction.objects.filter(status__in=['pending', 'processing']),
        'amount',
    )
    wallet_balance_total = decimal_total(Wallet.objects.all(), 'balance')
    prize_pool_total = decimal_total(PrizePool.objects.all(), 'prize_pool_amount')
    sponsor_budget_total = decimal_total(SponsorCampaign.objects.all(), 'budget')
    today_payments = Payment.objects.filter(created_at__date=today)
    month_transactions = PaymentTransaction.objects.filter(created_at__gte=month_start)
    month_transaction_amount = decimal_total(month_transactions, 'amount')
    today_new_users = User.objects.filter(date_joined__date=today).count()
    today_new_participants = MatchParticipant.objects.filter(registered_at__date=today).count()
    today_security_events = MatchSecurityEvent.objects.filter(created_at__date=today).count()
    today_ai_generations = AIGenerationLog.objects.filter(created_at__date=today).count()
    locked_sessions = MatchSession.objects.filter(is_active=True).count()
    flagged_sessions = MatchSession.objects.filter(risk_score__gt=0).count()
    blocked_rate_limits = RateLimitLog.objects.filter(blocked=True).count()
    frozen_wallets = Wallet.objects.filter(status='frozen').count()
    unanswered_notifications = Notification.objects.filter(status__in=['pending', 'failed']).count()
    question_count = Question.objects.count()
    official_score_count = MatchParticipant.objects.filter(status='approved', score__isnull=False).count()

    return Response({
        'user': user_payload(request.user),
        'generatedAt': now.isoformat(),
        'stats': [
            ceo_stat('Itilizatè', User.objects.count(), 'Users', 'violet'),
            ceo_stat('Òganizatè', OrganizerProfile.objects.count(), 'BriefcaseBusiness', 'gold'),
            ceo_stat('Jwè ofisyèl', PlayerProfile.objects.count(), 'Medal', 'violet'),
            ceo_stat('Match aktif', active_matches.count(), 'RadioTower', 'green'),
            ceo_stat('Peman ap tann', pending_payments_count, 'WalletCards', 'gold'),
            ceo_stat('Revni verifye', verified_payments_total + verified_credit_total, 'Banknote', 'green'),
            ceo_stat('Frais platfòm', platform_fees_total, 'BadgeDollarSign', 'green'),
            ceo_stat('Flags ouvè', open_flags.count(), 'ShieldAlert', 'red'),
        ],
        'finance': {
            'verifiedPaymentsTotal': decimal_to_float(verified_payments_total),
            'verifiedPaymentsTotalLabel': money_label(verified_payments_total),
            'verifiedCreditTotal': decimal_to_float(verified_credit_total),
            'verifiedCreditTotalLabel': money_label(verified_credit_total),
            'platformFeesTotal': decimal_to_float(platform_fees_total),
            'platformFeesTotalLabel': money_label(platform_fees_total),
            'prizeDistributedTotal': decimal_to_float(prize_distributed_total),
            'prizeDistributedTotalLabel': money_label(prize_distributed_total),
            'ledgerEntries': LedgerEntry.objects.count(),
            'pendingPayouts': OrganizerPayout.objects.filter(status='pending').count(),
            'pendingWithdrawals': WithdrawalRequest.objects.filter(status='pending').count(),
            'pendingRefunds': Refund.objects.filter(status='pending').count(),
        },
        'moneyOps': {
            'transactions': PaymentTransaction.objects.count(),
            'transactionsTotal': decimal_to_float(total_transaction_amount),
            'transactionsTotalLabel': money_label(total_transaction_amount),
            'verifiedTransactionsTotal': decimal_to_float(verified_transaction_amount),
            'verifiedTransactionsTotalLabel': money_label(verified_transaction_amount),
            'pendingTransactionsTotal': decimal_to_float(pending_transaction_amount),
            'pendingTransactionsTotalLabel': money_label(pending_transaction_amount),
            'monthTransactionsTotal': decimal_to_float(month_transaction_amount),
            'monthTransactionsTotalLabel': money_label(month_transaction_amount),
            'wallets': Wallet.objects.count(),
            'walletBalanceTotal': decimal_to_float(wallet_balance_total),
            'walletBalanceTotalLabel': money_label(wallet_balance_total),
            'frozenWallets': frozen_wallets,
            'prizePools': PrizePool.objects.count(),
            'lockedPrizePools': PrizePool.objects.filter(status='locked').count(),
            'distributedPrizePools': PrizePool.objects.filter(status='distributed').count(),
            'prizePoolTotal': decimal_to_float(prize_pool_total),
            'prizePoolTotalLabel': money_label(prize_pool_total),
            'pendingDistributions': PrizeDistribution.objects.filter(status='pending').count(),
            'paidDistributions': PrizeDistribution.objects.filter(status='paid').count(),
        },
        'operations': {
            'totalMatches': Match.objects.count(),
            'completedMatches': completed_matches.count(),
            'totalParticipants': MatchParticipant.objects.count(),
            'approvedParticipants': MatchParticipant.objects.filter(status='approved').count(),
            'pendingParticipants': MatchParticipant.objects.filter(status='pending').count(),
            'practiceSessions': QuizSession.objects.filter(completed=True).count(),
            'tournaments': Tournament.objects.count(),
            'activeSubscriptions': active_subscriptions.count(),
            'openDisputes': Dispute.objects.filter(status__in=['open', 'reviewing']).count(),
        },
        'growth': {
            'sponsors': Sponsor.objects.count(),
            'activeSponsors': Sponsor.objects.filter(is_active=True).count(),
            'activeAds': LocalAd.objects.filter(is_active=True).count(),
            'campaigns': SponsorCampaign.objects.count(),
            'adPlacements': AdPlacement.objects.filter(is_active=True).count(),
            'adImpressions': AdImpression.objects.count(),
            'adClicks': AdClick.objects.count(),
            'banners': Banner.objects.count(),
            'activeBanners': Banner.objects.filter(is_active=True).count(),
            'sponsorBudgetTotal': decimal_to_float(sponsor_budget_total),
            'sponsorBudgetTotalLabel': money_label(sponsor_budget_total),
        },
        'today': {
            'newUsers': today_new_users,
            'newParticipants': today_new_participants,
            'payments': today_payments.count(),
            'paymentsTotal': decimal_to_float(decimal_total(today_payments, 'amount')),
            'paymentsTotalLabel': money_label(decimal_total(today_payments, 'amount')),
            'securityEvents': today_security_events,
            'aiGenerations': today_ai_generations,
        },
        'integrity': {
            'matchSessions': MatchSession.objects.count(),
            'activeSessions': locked_sessions,
            'flaggedSessions': flagged_sessions,
            'deviceFingerprints': DeviceFingerprint.objects.count(),
            'ipLogs': IPLog.objects.count(),
            'rateLimitLogs': RateLimitLog.objects.count(),
            'blockedRateLimits': blocked_rate_limits,
            'securityEvents': MatchSecurityEvent.objects.count(),
            'answerLogs': MatchAnswerLog.objects.count(),
        },
        'content': {
            'questions': question_count,
            'categories': Category.objects.count(),
            'aiGenerations': AIGenerationLog.objects.count(),
            'practiceSessions': QuizSession.objects.count(),
            'completedPracticeSessions': QuizSession.objects.filter(completed=True).count(),
            'officialScores': official_score_count,
        },
        'support': {
            'notifications': Notification.objects.count(),
            'pendingNotifications': Notification.objects.filter(status='pending').count(),
            'failedNotifications': Notification.objects.filter(status='failed').count(),
            'unansweredNotifications': unanswered_notifications,
            'openDisputes': Dispute.objects.filter(status__in=['open', 'reviewing']).count(),
            'resolvedDisputes': Dispute.objects.filter(status='resolved').count(),
        },
        'pendingPayments': pending_payment_items,
        'matches': [ceo_match_payload(match, request) for match in recent_matches],
        'organizers': [ceo_organizer_payload(profile) for profile in organizers],
        'topOrganizers': [ceo_organizer_payload(profile) for profile in top_organizers],
        'fraudFlags': [ceo_fraud_payload(flag) for flag in recent_flags],
        'sponsors': [ceo_sponsor_payload(sponsor) for sponsor in sponsors],
        'plans': [ceo_plan_payload(plan) for plan in SubscriptionPlan.objects.order_by('price_per_month')],
        'categories': [
            {
                **category_payload(category),
                'questionCount': category.question_count,
                'readyForPractice': category.question_count >= 10,
            }
            for category in categories
        ],
        'transactions': [ceo_transaction_payload(item) for item in recent_transactions],
        'wallets': [ceo_wallet_payload(item) for item in recent_wallets],
        'withdrawals': [ceo_withdrawal_payload(item) for item in recent_withdrawals],
        'refunds': [ceo_refund_payload(item) for item in recent_refunds],
        'disputes': [ceo_dispute_payload(item) for item in recent_disputes],
        'tournaments': [ceo_tournament_payload(item) for item in recent_tournaments],
        'rooms': [ceo_room_payload(item) for item in recent_rooms],
        'aiGenerations': [ceo_ai_payload(item) for item in recent_ai],
        'securityEvents': [ceo_security_event_payload(item) for item in recent_security_events],
        'notifications': [
            ceo_notification_payload(item)
            for item in Notification.objects.select_related('user', 'organizer__user', 'player_profile').order_by('-created_at')[:10]
        ],
        'audit': [ceo_audit_payload(log) for log in recent_audit],
        'system': {
            'staffOnlyApi': True,
            'publicNavigation': 'hidden',
            'publicLinks': False,
            'frontendRoute': '/ceo',
            'apiPrefix': '/api/ceo/',
            'environment': 'production' if not settings.DEBUG else 'development',
            'debug': settings.DEBUG,
            'mediaUrl': settings.MEDIA_URL,
            'staticUrl': settings.STATIC_URL,
        },
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ceo_payment_action(request, source, item_id):
    denied = staff_denied_response(request)
    if denied:
        return denied
    action = (request.data.get('action') or '').strip()
    note = (request.data.get('note') or '').strip()
    if action not in ['verify', 'reject']:
        return Response({'detail': 'Aksyon an pa valid.'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        if source == 'payment':
            payment = get_object_or_404(
                Payment.objects.select_for_update().select_related('tournament', 'private_room'),
                id=item_id,
            )
            payment.status = 'verified' if action == 'verify' else 'rejected'
            payment.verified_at = timezone.now() if action == 'verify' else None
            if note:
                payment.admin_notes = note
            payment.save(update_fields=['status', 'verified_at', 'admin_notes'])
            if payment.tournament:
                registration = (
                    TournamentRegistration.objects.filter(
                        tournament=payment.tournament,
                        player_name=payment.player_name,
                    )
                    .order_by('-registered_at')
                    .first()
                )
                if registration:
                    registration.payment_verified = action == 'verify'
                    if action == 'verify':
                        registration.payment_reference = (
                            payment.gateway_transaction_id
                            or payment.reference
                            or payment.gateway_order_id
                            or registration.payment_reference
                        )
                    registration.save(update_fields=['payment_verified', 'payment_reference'])
            target_payload = ceo_payment_payload('payment', payment)
        elif source == 'credit_purchase':
            purchase = get_object_or_404(
                CreditPurchase.objects.select_for_update().select_related('organizer__user', 'pack'),
                id=item_id,
            )
            was_verified = purchase.payment_verified
            purchase.payment_verified = action == 'verify'
            purchase.save(update_fields=['payment_verified'])
            if action == 'verify' and not was_verified:
                purchase.organizer.credit_balance += purchase.matches_added
                purchase.organizer.save(update_fields=['credit_balance'])
            if action == 'reject' and was_verified:
                purchase.organizer.credit_balance = max(purchase.organizer.credit_balance - purchase.matches_added, 0)
                purchase.organizer.save(update_fields=['credit_balance'])
            target_payload = ceo_payment_payload('credit_purchase', purchase)
        else:
            return Response({'detail': 'Sous peman an pa valid.'}, status=status.HTTP_400_BAD_REQUEST)

        AuditLog.objects.create(
            actor=request.user,
            action=f'ceo_payment_{action}',
            target_type=source,
            target_id=str(item_id),
            ip_address=client_ip(request),
            user_agent=request_user_agent(request),
            metadata={'note': note},
        )

    return Response({'item': target_payload})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ceo_match_action(request, slug):
    denied = staff_denied_response(request)
    if denied:
        return denied
    action = (request.data.get('action') or '').strip()
    match = get_object_or_404(
        Match.objects.select_related('organizer__user', 'category').prefetch_related('participants'),
        slug=slug,
    )

    if action == 'cancel':
        match.status = 'cancelled'
        match.save(update_fields=['status', 'updated_at'])
    elif action == 'complete':
        if match.participants.filter(status='approved', score__isnull=False).exists():
            finalize_match_results(match)
            match.refresh_from_db()
        else:
            match.status = 'completed'
            match.completed_at = timezone.now()
            match.save(update_fields=['status', 'completed_at', 'updated_at'])
    elif action == 'reopen':
        if match.status not in ['cancelled', 'expired', 'completed', 'draft']:
            return Response({'detail': 'Match sa a deja aktif.'}, status=status.HTTP_400_BAD_REQUEST)
        match.status = 'pending'
        match.save(update_fields=['status', 'updated_at'])
    else:
        return Response({'detail': 'Aksyon match la pa valid.'}, status=status.HTTP_400_BAD_REQUEST)

    AuditLog.objects.create(
        actor=request.user,
        action=f'ceo_match_{action}',
        target_type='match',
        target_id=str(match.id),
        ip_address=client_ip(request),
        user_agent=request_user_agent(request),
        metadata={'slug': match.slug},
    )
    return Response({'match': ceo_match_payload(match, request)})


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def ceo_sponsor_action(request, sponsor_id):
    denied = staff_denied_response(request)
    if denied:
        return denied
    action = (request.data.get('action') or '').strip()
    sponsor = get_object_or_404(Sponsor, id=sponsor_id)
    if action == 'activate':
        sponsor.is_active = True
    elif action == 'pause':
        sponsor.is_active = False
    else:
        return Response({'detail': 'Aksyon sponsor a pa valid.'}, status=status.HTTP_400_BAD_REQUEST)
    sponsor.save(update_fields=['is_active'])
    AuditLog.objects.create(
        actor=request.user,
        action=f'ceo_sponsor_{action}',
        target_type='sponsor',
        target_id=str(sponsor.id),
        ip_address=client_ip(request),
        user_agent=request_user_agent(request),
    )
    return Response({'sponsor': ceo_sponsor_payload(sponsor)})


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def dashboard(request):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    matches = list(
        profile.matches.select_related('category')
        .prefetch_related('participants')
        .order_by('-created_at')[:50]
    )
    recent_matches = matches[:20]
    verified_purchases = list(profile.credit_purchases.filter(payment_verified=True).select_related('pack'))
    recent_purchases = list(profile.credit_purchases.select_related('pack').order_by('-created_at')[:8])
    total_purchased = sum(purchase.matches_added for purchase in verified_purchases)
    total_participants = sum(match.approved_count for match in matches)
    total_pending = sum(match.pending_count for match in matches)
    total_finishers = sum(match.finishers_count for match in matches)
    completed_matches = sum(1 for match in matches if match.status == 'completed')
    active_subscription = profile.active_subscription
    plans = list(SubscriptionPlan.objects.filter(is_active=True).order_by('price_per_month')[:6])

    monthly_count = 0
    if active_subscription:
        monthly_count = profile.matches.filter(created_at__gte=active_subscription.start_date).count()

    return Response({
        'user': user_payload(request.user),
        'profile': organizer_profile_payload(profile),
        'subscription': subscription_payload(active_subscription),
        'stats': {
            'totalMatches': profile.matches.count(),
            'completedMatches': completed_matches,
            'totalParticipants': total_participants,
            'pendingParticipants': total_pending,
            'totalFinishers': total_finishers,
            'creditBalance': profile.credit_balance,
            'creditsPurchased': total_purchased,
            'creditsUsed': max(total_purchased - profile.credit_balance, 0),
            'averageRating': profile.average_rating,
            'totalRatings': profile.total_ratings,
            'monthlyMatches': monthly_count,
        },
        'matches': [match_payload(match, request) for match in recent_matches],
        'plans': [plan_payload(plan, index) for index, plan in enumerate(plans)],
        'creditPurchases': [credit_purchase_payload(purchase) for purchase in recent_purchases],
        'actions': dashboard_action_payload(request),
    })


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def match_create_options(request):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    return Response(create_match_options_payload(profile))


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def question_assistant(request):
    raw_category_id = request.data.get('categoryId') or None
    category = None
    if raw_category_id:
        category_id = parse_int(raw_category_id, 0)
        category = Category.objects.filter(id=category_id).first()
    topic = (
        (request.data.get('topic') or '').strip()
        or (category.name if category else '')
        or 'Kilti jeneral'
    )
    if not category:
        category = assistant_category_from_topic(topic)
    count = request.data.get('count') or request.data.get('totalQuestions') or 10
    level = (request.data.get('level') or 'mixed').strip()

    payload = question_assistant_payload(topic, count, level, category)
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    AIGenerationLog.objects.create(
        user=request.user,
        organizer=profile,
        topic=topic,
        prompt=f'level={level}; count={count}',
        output=payload,
        model_name='local-draft-assistant',
        tokens_used=0,
    )
    return Response(payload)


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def create_match(request):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    subscription = profile.active_subscription
    if not subscription or not subscription.plan:
        return Response(
            {'detail': 'Ou bezwen yon abònman aktif pou kreye konkou.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    plan = subscription.plan
    monthly_count = profile.matches.filter(created_at__gte=subscription.start_date).count()
    if plan.max_matches_per_month > 0 and monthly_count >= plan.max_matches_per_month:
        return Response(
            {'detail': f'Limit mwa a ({plan.max_matches_per_month} match) depase.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    title = (request.data.get('title') or '').strip()
    if not title:
        return Response(
            {'detail': 'Antre non match la.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    max_participants = parse_int(request.data.get('maxParticipants'), 50)
    total_questions = parse_int(request.data.get('totalQuestions'), 10)
    time_per_question = parse_int(request.data.get('timePerQuestion'), 30)
    quiz_duration_minutes = parse_int(request.data.get('quizDurationMinutes'), 10)
    results_delay_minutes = parse_int(request.data.get('resultsDelayMinutes'), 15)
    entry_fee = parse_decimal(request.data.get('entryFee'), '0')
    first_prize_pct = parse_decimal(request.data.get('firstPrizePct'), '50')
    second_prize_pct = parse_decimal(request.data.get('secondPrizePct'), '30')
    third_prize_pct = parse_decimal(request.data.get('thirdPrizePct'), '15')
    platform_fee_pct = Decimal('5')
    age_limit = parse_int(request.data.get('ageLimit'), 0)
    raw_category_id = request.data.get('categoryId') or None
    category_id = parse_int(raw_category_id, 0) if raw_category_id else None
    generated_questions = request.data.get('generatedQuestions') or []
    if not isinstance(generated_questions, list):
        generated_questions = []
    theme = request.data.get('theme') or ''
    access_code = (request.data.get('accessCode') or '').strip()
    description = (request.data.get('description') or '').strip()
    rules = (request.data.get('rules') or '').strip()
    if not rules:
        rules = build_default_match_rules(
            total_questions,
            time_per_question,
            quiz_duration_minutes,
            results_delay_minutes,
            entry_fee,
            platform_fee_pct,
        )

    if max_participants < 1:
        return Response({'detail': 'Kantite patisipan an dwe omwen 1.'}, status=status.HTTP_400_BAD_REQUEST)
    if total_questions < 1:
        return Response({'detail': 'Kantite kesyon an dwe omwen 1.'}, status=status.HTTP_400_BAD_REQUEST)
    if time_per_question < 5:
        return Response({'detail': 'Tan pou chak kesyon dwe omwen 5 segonn.'}, status=status.HTTP_400_BAD_REQUEST)
    if entry_fee < 0:
        return Response({'detail': 'Frè antre a pa ka negatif.'}, status=status.HTTP_400_BAD_REQUEST)

    if plan.max_participants_per_match > 0 and max_participants > plan.max_participants_per_match:
        return Response(
            {'detail': f'Plan {plan.name} pèmèt jiska {plan.max_participants_per_match} patisipan sèlman.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if plan.max_questions_per_match > 0 and total_questions > plan.max_questions_per_match:
        return Response(
            {'detail': f'Plan {plan.name} pèmèt jiska {plan.max_questions_per_match} kesyon sèlman.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if entry_fee > 0 and profile.credit_balance < 1:
        return Response(
            {'detail': 'Ou bezwen omwen 1 kredi pou kreye yon match peye.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    total_distribution = first_prize_pct + second_prize_pct + third_prize_pct + platform_fee_pct
    if total_distribution != Decimal('100'):
        return Response(
            {'detail': 'Distribisyon an dwe fè 100%: 1ye + 2yèm + 3yèm + 5% frais platfòm.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if raw_category_id and not category_id:
        return Response({'detail': 'Kategori a pa valid.'}, status=status.HTTP_400_BAD_REQUEST)
    if category_id and not Category.objects.filter(id=category_id).exists():
        return Response({'detail': 'Kategori a pa egziste.'}, status=status.HTTP_400_BAD_REQUEST)
    if generated_questions and not category_id:
        category_slug = f'ai-{slug_from_text(theme or title)}'
        category, _ = Category.objects.get_or_create(
            slug=category_slug,
            defaults={
                'name': f'AI Draft — {title[:40]}',
                'description': 'Kesyon draft òganizatè a jenere ak assistant lan.',
                'icon': '✨',
            },
        )
        category_id = category.id

    scheduled_at = parse_api_datetime(
        request.data.get('scheduledAt'),
        timezone.now() + timedelta(hours=1),
    )
    registration_end_date = parse_api_datetime(
        request.data.get('registrationEndDate'),
        None,
    ) if request.data.get('registrationEndDate') else None

    with transaction.atomic():
        match = Match.objects.create(
            organizer=profile,
            title=title,
            description=description,
            theme=theme,
            rules=rules,
            category_id=category_id,
            max_participants=max_participants,
            scheduled_at=scheduled_at,
            registration_end_date=registration_end_date,
            total_questions=total_questions,
            quiz_duration_minutes=quiz_duration_minutes,
            results_delay_minutes=results_delay_minutes,
            time_per_question=time_per_question,
            entry_fee=entry_fee,
            age_limit=age_limit or None,
            first_prize_pct=first_prize_pct,
            second_prize_pct=second_prize_pct,
            third_prize_pct=third_prize_pct,
            platform_fee_pct=platform_fee_pct,
            access_code=access_code,
            status='pending',
        )

        created_question_ids = []
        allowed_points = {20, 30, 50, 100}
        allowed_answers = {'a', 'b', 'c', 'd'}
        allowed_difficulties = {'fasil', 'mwayen', 'difisil'}
        for item in generated_questions[:total_questions]:
            if not isinstance(item, dict):
                continue
            text = (item.get('text') or '').strip()
            option_a = (item.get('optionA') or '').strip()
            option_b = (item.get('optionB') or '').strip()
            option_c = (item.get('optionC') or '').strip()
            option_d = (item.get('optionD') or '').strip()
            if not all([text, option_a, option_b, option_c, option_d, category_id]):
                continue
            difficulty = (item.get('difficulty') or 'mwayen').strip()
            if difficulty not in allowed_difficulties:
                difficulty = 'mwayen'
            points = parse_int(item.get('points'), ai_point_for_difficulty(difficulty))
            if points not in allowed_points:
                points = ai_point_for_difficulty(difficulty)
            correct_answer = (item.get('correctAnswer') or 'a').strip().lower()
            if correct_answer not in allowed_answers:
                correct_answer = 'a'
            question = Question.objects.create(
                category_id=category_id,
                text=text,
                option_a=option_a,
                option_b=option_b,
                option_c=option_c,
                option_d=option_d,
                correct_answer=correct_answer,
                difficulty=difficulty,
                points=points,
                explanation=(item.get('explanation') or '').strip(),
            )
            created_question_ids.append(question.id)

        if created_question_ids:
            match.frozen_question_ids = ','.join(str(question_id) for question_id in created_question_ids[:total_questions])
            match.save(update_fields=['frozen_question_ids', 'updated_at'])

        if match.entry_fee > 0:
            profile.credit_balance -= 1
        profile.total_matches_created += 1
        profile.save(update_fields=['credit_balance', 'total_matches_created'])

    return Response(
        {
            'match': match_payload(match, request),
            'dashboard': {
                'creditBalance': profile.credit_balance,
                'totalMatchesCreated': profile.total_matches_created,
            },
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
@permission_classes([IsAuthenticated])
def manage_match_detail(request, slug):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    match = get_object_or_404(
        Match.objects.select_related('organizer__user', 'category').prefetch_related('participants'),
        slug=slug,
        organizer=profile,
    )
    sync_match_status(match)
    return Response(match_manage_payload(match, request))


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def match_participant_action(request, slug, participant_id):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    match = get_object_or_404(Match, slug=slug, organizer=profile)
    participant = get_object_or_404(MatchParticipant, id=participant_id, match=match)
    action = (request.data.get('action') or '').strip()

    if match.status not in ['pending', 'ready']:
        return Response(
            {'detail': 'Ou ka modifye patisipan sèlman avan match la lanse.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if action == 'approve':
        if match.approved_count >= match.max_participants and participant.status != 'approved':
            return Response({'detail': 'Match la plen.'}, status=status.HTTP_400_BAD_REQUEST)
        participant.status = 'approved'
    elif action == 'reject':
        participant.status = 'rejected'
    else:
        return Response({'detail': 'Aksyon an pa valid.'}, status=status.HTTP_400_BAD_REQUEST)

    participant.save(update_fields=['status'])
    return Response({
        'participant': participant_payload(participant, request),
        'match': match_payload(match, request),
    })


@api_view(['POST'])
@permission_classes([IsAuthenticated])
def launch_match_api(request, slug):
    profile, _ = OrganizerProfile.objects.get_or_create(user=request.user)
    match = get_object_or_404(Match, slug=slug, organizer=profile)

    if match.status not in ['pending', 'ready']:
        return Response({'detail': 'Match sa a pa pare pou lanse.'}, status=status.HTTP_400_BAD_REQUEST)
    if match.approved_count < 1:
        return Response({'detail': 'Pa gen ase patisipan apwouve pou lanse match la.'}, status=status.HTTP_400_BAD_REQUEST)

    questions = ordered_questions(parse_question_id_list(match.frozen_question_ids))
    if not questions:
        queryset = Question.objects.all()
        if match.category:
            queryset = queryset.filter(category=match.category)
        questions = list(queryset.order_by('?')[:match.total_questions])
    if not questions:
        return Response({'detail': 'Pa gen kesyon disponib pou match sa a.'}, status=status.HTTP_400_BAD_REQUEST)

    if not match.random_per_player:
        match.frozen_question_ids = ','.join(str(question.id) for question in questions)
    match.status = 'in_progress'
    match.launched_at = timezone.now()
    match.save(update_fields=['frozen_question_ids', 'status', 'launched_at', 'updated_at'])

    return Response(match_manage_payload(match, request))


@api_view(['GET', 'POST'])
def public_match_detail(request, slug):
    match = get_object_or_404(
        Match.objects.select_related('organizer__user', 'category'),
        slug=slug,
    )
    sync_match_status(match)

    if request.method == 'GET':
        return Response(public_match_payload(match, request))

    action = (request.data.get('action') or 'register').strip()
    player_name = (request.data.get('playerName') or request.data.get('player_name') or '').strip()

    if action == 'play':
        if not player_name:
            return Response({'detail': 'Antre non w.'}, status=status.HTTP_400_BAD_REQUEST)
        try:
            participant = MatchParticipant.objects.get(match=match, player_name=player_name, status='approved')
        except MatchParticipant.DoesNotExist:
            return Response(
                {'detail': 'Non sa a pa apwouve oswa pa egziste nan match sa a.'},
                status=status.HTTP_404_NOT_FOUND,
            )
        redirect_url = (
            frontend_url(f'/results/matches/{match.slug}/{participant.token}')
            if participant.score is not None
            else frontend_url(f'/play/matches/{match.slug}/{participant.token}')
        )
        return Response({'redirectUrl': redirect_url, 'participant': participant_payload(participant, request)})

    if match.status not in ['pending', 'ready']:
        return Response({'detail': 'Match sa a pa aksepte enskripsyon ankò.'}, status=status.HTTP_400_BAD_REQUEST)
    if match.close_at and timezone.now() > match.close_at:
        return Response({'detail': 'Dat enskripsyon an pase. Match la fèmen.'}, status=status.HTTP_400_BAD_REQUEST)
    if not player_name:
        return Response({'detail': 'Antre non w.'}, status=status.HTTP_400_BAD_REQUEST)

    access_code = (request.data.get('accessCode') or request.data.get('access_code') or '').strip()
    if match.access_code and access_code != match.access_code:
        return Response({'detail': 'Kòd aksè a pa kòrèk.'}, status=status.HTTP_400_BAD_REQUEST)
    if MatchParticipant.objects.filter(match=match, player_name=player_name).exists():
        return Response(
            {'detail': 'Non sa a deja enskri. Tann validasyon admin oswa itilize yon lòt non.'},
            status=status.HTTP_400_BAD_REQUEST,
        )
    if match.approved_count >= match.max_participants:
        return Response({'detail': 'Match la plen.'}, status=status.HTTP_400_BAD_REQUEST)

    participant = MatchParticipant.objects.create(
        match=match,
        player_name=player_name,
        email=(request.data.get('email') or '').strip(),
        phone=(request.data.get('phone') or '').strip(),
        status='pending',
    )
    return Response(
        {
            **public_match_payload(match, request),
            'registered': True,
            'participant': participant_payload(participant, request),
            'confirmationUrl': frontend_url(f'/matches/{match.slug}/confirmation/{participant.token}'),
            'message': 'Ou enskri. Òganizatè a ap valide aksè/peman an avan match la lanse.',
        },
        status=status.HTTP_201_CREATED,
    )


@api_view(['GET'])
def player_match_detail(request, slug, token):
    participant = get_object_or_404(
        MatchParticipant.objects.select_related('match__organizer__user', 'match__category'),
        match__slug=slug,
        token=token,
    )
    return Response(player_match_payload(participant.match, participant, request))


@api_view(['POST'])
def player_match_start(request, slug, token):
    participant = get_object_or_404(
        MatchParticipant.objects.select_related('match__organizer__user', 'match__category'),
        match__slug=slug,
        token=token,
    )
    match = participant.match
    sync_match_status(match)

    if participant.score is not None:
        return Response({
            'done': True,
            'redirectUrl': frontend_url(f'/results/matches/{match.slug}/{participant.token}'),
            'participant': participant_payload(participant, request),
        })
    if participant.status != 'approved':
        return Response({'detail': 'Ou poko apwouve. Tann validasyon òganizatè a.'}, status=status.HTTP_403_FORBIDDEN)
    if match.status != 'in_progress':
        return Response({'detail': 'Match la poko lanse.'}, status=status.HTTP_400_BAD_REQUEST)
    if match.close_at and timezone.now() > match.close_at:
        return Response({'detail': 'Tan match la fini.'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        participant = MatchParticipant.objects.select_for_update().select_related('match').get(pk=participant.pk)
        question_ids = participant_question_ids(participant)
        if not question_ids:
            questions = select_questions_for_player(match)
            if not questions:
                return Response({'detail': 'Pa gen kesyon disponib pou match sa a.'}, status=status.HTTP_400_BAD_REQUEST)
            question_ids = [question.id for question in questions]
            participant.question_ids = ','.join(str(question_id) for question_id in question_ids)
            participant.current_question_index = 0
            participant.current_score = 0
        else:
            questions = ordered_questions(question_ids)

        if participant.current_question_index >= len(question_ids):
            participant.current_question_index = 0

        if not participant.started_at:
            participant.started_at = timezone.now()
        if not participant.attempt_locked:
            participant.attempt_locked = True
            participant.started_ip = client_ip(request)
            participant.started_user_agent = request_user_agent(request)
        participant.current_question_started_at = timezone.now()
        participant.last_activity_at = timezone.now()
        participant.save(update_fields=[
            'question_ids',
            'current_question_index',
            'current_score',
            'current_question_started_at',
            'started_at',
            'attempt_locked',
            'started_ip',
            'started_user_agent',
            'last_activity_at',
        ])
        log_security_event(participant, 'match_started', request, {'question_count': len(question_ids)})

    current_question = ordered_questions([question_ids[participant.current_question_index]])[0]
    return Response({
        **player_match_payload(match, participant, request),
        'question': question_payload(current_question, match.time_per_question),
        'questionIndex': participant.current_question_index,
        'total': len(question_ids),
        'maxScore': total_possible_points(question_ids),
        'score': participant.current_score,
    })


@api_view(['POST'])
def player_match_answer(request, slug, token):
    participant = get_object_or_404(
        MatchParticipant.objects.select_related('match__organizer__user', 'match__category'),
        match__slug=slug,
        token=token,
    )
    match = participant.match
    question_id = parse_int(request.data.get('questionId') or request.data.get('question_id'))
    selected = (request.data.get('answer') or '').strip().lower()
    rate_key = f'match-answer:{participant.pk}:{client_ip(request) or "unknown"}'
    if not rate_limit_allowed(rate_key, limit=40, window_seconds=60):
        log_security_event(participant, 'rate_limited_answer', request, {'question_id': question_id})
        return Response({'detail': 'Twòp aksyon rapid. Tann yon ti moman.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    if participant.score is not None:
        return Response({
            'done': True,
            'redirectUrl': frontend_url(f'/results/matches/{match.slug}/{participant.token}'),
            'participant': participant_payload(participant, request),
        })
    if participant.status != 'approved':
        return Response({'detail': 'Ou poko apwouve pou jwe match sa a.'}, status=status.HTTP_403_FORBIDDEN)
    if not selected:
        return Response({'detail': 'Chwazi yon repons.'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        participant = MatchParticipant.objects.select_for_update().select_related('match').get(pk=participant.pk)
        question_ids = participant_question_ids(participant)
        if not question_ids:
            return Response({'detail': 'Quiz la poko kòmanse.'}, status=status.HTTP_400_BAD_REQUEST)
        if participant.current_question_index >= len(question_ids):
            return Response({'detail': 'Tout kesyon yo deja trete.'}, status=status.HTTP_400_BAD_REQUEST)

        expected_question_id = question_ids[participant.current_question_index]
        if question_id != expected_question_id:
            log_security_event(participant, 'wrong_question_replay', request, {
                'sent_question_id': question_id,
                'expected_question_id': expected_question_id,
            })
            return Response({'detail': 'Kesyon sa a pa aktif ankò.'}, status=status.HTTP_400_BAD_REQUEST)
        if MatchAnswerLog.objects.filter(participant=participant, question_id=expected_question_id).exists():
            log_security_event(participant, 'duplicate_answer', request, {'question_id': expected_question_id})
            return Response(
                {'detail': 'Repons kesyon sa a deja anrejistre.'},
                status=status.HTTP_409_CONFLICT,
            )

        question = get_object_or_404(Question, id=expected_question_id)
        time_limit = question_time_limit(question, match.time_per_question)
        started_at = participant.current_question_started_at
        elapsed_seconds = time_limit
        if started_at:
            elapsed_seconds = int((timezone.now() - started_at).total_seconds())
        elapsed_seconds = max(0, min(elapsed_seconds, time_limit))
        is_correct = selected == question.correct_answer
        points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)
        current_score = participant.current_score + points_awarded if is_correct else participant.current_score
        next_index = participant.current_question_index + 1
        participant.current_score = current_score
        participant.current_question_index = next_index
        participant.last_activity_at = timezone.now()

        _, answer_created = MatchAnswerLog.objects.get_or_create(
            participant=participant,
            question=question,
            defaults={
                'selected_answer': selected,
                'is_correct': is_correct,
                'points_awarded': points_awarded,
                'question_points': question.points,
                'answered_in_seconds': elapsed_seconds,
                'question_index': next_index - 1,
                'ip_address': client_ip(request),
                'user_agent': request_user_agent(request),
            },
        )
        if not answer_created:
            log_security_event(participant, 'duplicate_answer_integrity', request, {'question_id': expected_question_id})
            return Response(
                {'detail': 'Repons kesyon sa a deja anrejistre.'},
                status=status.HTTP_409_CONFLICT,
            )

        if next_index >= len(question_ids):
            now = timezone.now()
            participant.score = current_score
            participant.total_questions = total_possible_points(question_ids)
            participant.played_at = now
            if participant.started_at:
                participant.time_taken_seconds = int((now - participant.started_at).total_seconds())
            participant.save(update_fields=[
                'current_score',
                'current_question_index',
                'score',
                'total_questions',
                'played_at',
                'time_taken_seconds',
                'last_activity_at',
            ])
            PlayerProfile.objects.get_or_create(player_name=participant.player_name)
            update_profile_quiz(participant.player_name, current_score)
            if (
                match.participants.filter(status='approved').exists()
                and not match.participants.filter(status='approved', score__isnull=True).exists()
            ):
                finalize_match_results(match)
            return Response({
                **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
                'done': True,
                'redirectUrl': frontend_url(f'/results/matches/{match.slug}/{participant.token}'),
            })

        next_question = get_object_or_404(Question, id=question_ids[next_index])
        participant.current_question_started_at = timezone.now()
        participant.save(update_fields=[
            'current_score',
            'current_question_index',
            'current_question_started_at',
            'last_activity_at',
        ])

    return Response({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
        'done': False,
        'nextQuestion': question_payload(next_question, match.time_per_question),
        'questionIndex': next_index,
        'total': len(question_ids),
    })


@api_view(['GET'])
def practice_options(request):
    player_name = (request.query_params.get('playerName') or request.query_params.get('player_name') or '').strip()
    categories = (
        Category.objects.annotate(question_count=Count('questions'))
        .filter(question_count__gt=0)
        .order_by('name')
    )
    payload = {
        'questionCount': 10,
        'categories': [
            {
                **category_payload(category),
                'questionCount': category.question_count,
                'ready': category.question_count >= 10,
            }
            for category in categories
        ],
        'history': [],
        'bestScore': 0,
        'attempts': 0,
        'note': 'Pratik gratis: 10 kesyon chak fwa.',
    }
    if player_name:
        base_sessions = QuizSession.objects.filter(player_name__iexact=player_name, completed=True)
        sessions = list(
            base_sessions
            .select_related('category')
            .order_by('-created_at')[:10]
        )
        payload['history'] = [practice_history_payload(session) for session in sessions]
        payload['attempts'] = base_sessions.count()
        payload['bestScore'] = base_sessions.aggregate(best=Max('score'))['best'] or 0
    return Response(payload)


@api_view(['POST'])
def practice_start(request):
    player_name = (request.data.get('playerName') or request.data.get('player_name') or '').strip()[:100]
    category_id = parse_int(request.data.get('categoryId') or request.data.get('category_id'), 0)
    if not player_name:
        return Response({'detail': 'Antre non w pou score pratik la ka rete nan istorik ou.'}, status=status.HTTP_400_BAD_REQUEST)

    queryset = Question.objects.select_related('category').all()
    category = None
    if category_id:
        category = get_object_or_404(Category, id=category_id)
        queryset = queryset.filter(category=category)

    if queryset.count() < 10:
        return Response(
            {'detail': 'Nou bezwen omwen 10 kesyon pou lanse pratik sa a.'},
            status=status.HTTP_400_BAD_REQUEST,
        )

    questions = list(queryset.order_by('?')[:10])
    question_ids = [question.id for question in questions]
    now = timezone.now()
    session = QuizSession.objects.create(
        player_name=player_name,
        category=category,
        score=0,
        total_questions=total_possible_points(question_ids),
        completed=False,
        question_ids=','.join(str(question_id) for question_id in question_ids),
        current_question_index=0,
        current_question_started_at=now,
    )
    return Response(practice_session_payload(session, request), status=status.HTTP_201_CREATED)


@api_view(['GET'])
def practice_session(request, session_id):
    session = get_object_or_404(QuizSession.objects.select_related('category'), session_id=session_id)
    return Response(practice_session_payload(session, request))


@api_view(['POST'])
def practice_answer(request, session_id):
    session = get_object_or_404(QuizSession.objects.select_related('category'), session_id=session_id)
    question_id = parse_int(request.data.get('questionId') or request.data.get('question_id'))
    selected = (request.data.get('answer') or '').strip().lower()
    rate_key = f'practice-answer:{session.pk}:{client_ip(request) or "unknown"}'
    if not rate_limit_allowed(rate_key, limit=40, window_seconds=60):
        return Response({'detail': 'Twòp aksyon rapid. Tann yon ti moman.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)
    if session.completed:
        return Response({'done': True, **practice_session_payload(session, request)})
    if not selected:
        return Response({'detail': 'Chwazi yon repons.'}, status=status.HTTP_400_BAD_REQUEST)

    with transaction.atomic():
        session = QuizSession.objects.select_for_update().select_related('category').get(pk=session.pk)
        question_ids = practice_question_ids(session)
        if not question_ids:
            return Response({'detail': 'Sesyon pratik sa a pa gen kesyon.'}, status=status.HTTP_400_BAD_REQUEST)
        if session.current_question_index >= len(question_ids):
            return Response({'detail': 'Tout kesyon yo deja trete.'}, status=status.HTTP_400_BAD_REQUEST)

        expected_question_id = question_ids[session.current_question_index]
        if question_id != expected_question_id:
            return Response({'detail': 'Kesyon sa a pa aktif ankò.'}, status=status.HTTP_400_BAD_REQUEST)
        if Answer.objects.filter(session=session, question_id=expected_question_id).exists():
            return Response(
                {'detail': 'Repons kesyon sa a deja anrejistre.'},
                status=status.HTTP_409_CONFLICT,
            )

        question = get_object_or_404(Question, id=expected_question_id)
        time_limit = question_time_limit(question, 30)
        started_at = session.current_question_started_at
        elapsed_seconds = time_limit
        if started_at:
            elapsed_seconds = int((timezone.now() - started_at).total_seconds())
        elapsed_seconds = max(0, min(elapsed_seconds, time_limit))
        is_correct = selected == question.correct_answer
        points_awarded = timed_question_score(question, is_correct, elapsed_seconds, time_limit)
        current_score = session.score + points_awarded if is_correct else session.score
        next_index = session.current_question_index + 1

        Answer.objects.create(
            session=session,
            question=question,
            selected_answer=selected if selected in ['a', 'b', 'c', 'd'] else 'x',
            is_correct=is_correct,
        )

        session.score = current_score
        session.current_question_index = next_index
        if next_index >= len(question_ids):
            session.completed = True
            session.total_questions = total_possible_points(question_ids)
            session.current_question_started_at = None
            session.save(update_fields=[
                'score',
                'current_question_index',
                'completed',
                'total_questions',
                'current_question_started_at',
            ])
            return Response({
                **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
                'done': True,
                **practice_session_payload(session, request),
            })

        next_question = get_object_or_404(Question, id=question_ids[next_index])
        session.current_question_started_at = timezone.now()
        session.save(update_fields=['score', 'current_question_index', 'current_question_started_at'])

    return Response({
        **score_response_payload(question, is_correct, points_awarded, elapsed_seconds, time_limit, current_score),
        'done': False,
        'nextQuestion': question_payload(next_question),
        'questionIndex': next_index,
        'total': len(question_ids),
        'maxScore': total_possible_points(question_ids),
        'score': current_score,
        'official': False,
        'countsForLeaderboard': False,
    })


@api_view(['GET'])
def practice_history(request):
    player_name = (request.query_params.get('playerName') or request.query_params.get('player_name') or '').strip()
    if not player_name:
        return Response({'detail': 'Antre non jwè a.'}, status=status.HTTP_400_BAD_REQUEST)
    base_sessions = QuizSession.objects.filter(player_name__iexact=player_name, completed=True)
    sessions = list(
        base_sessions
        .select_related('category')
        .order_by('-created_at')[:20]
    )
    return Response({
        'playerName': player_name,
        'results': [practice_history_payload(session) for session in sessions],
        'bestScore': base_sessions.aggregate(best=Max('score'))['best'] or 0,
        'attempts': base_sessions.count(),
        'countsForLeaderboard': False,
    })


@api_view(['POST'])
def player_match_security_event(request, slug, token):
    participant = get_object_or_404(
        MatchParticipant.objects.select_related('match'),
        match__slug=slug,
        token=token,
    )
    rate_key = f'match-security:{participant.pk}:{client_ip(request) or "unknown"}'
    if not rate_limit_allowed(rate_key, limit=30, window_seconds=60):
        return Response({'detail': 'Evènman yo limite pou kounye a.'}, status=status.HTTP_429_TOO_MANY_REQUESTS)

    event_type = (request.data.get('eventType') or request.data.get('event_type') or 'unknown').strip()
    detail = request.data.get('detail') if isinstance(request.data.get('detail'), dict) else {}
    event = log_security_event(participant, event_type, request, detail)
    participant.last_activity_at = timezone.now()
    participant.save(update_fields=['last_activity_at'])
    return Response({'ok': True, 'eventId': event.id})


@api_view(['GET'])
def player_match_result(request, slug, token):
    participant = get_object_or_404(
        MatchParticipant.objects.select_related('match__organizer__user', 'match__category'),
        match__slug=slug,
        token=token,
    )
    return Response(player_result_payload(participant.match, participant, request))


@api_view(['GET'])
def home(request):
    tournaments = homepage_tournaments()
    plans = list(SubscriptionPlan.objects.filter(is_active=True).order_by('price_per_month')[:3])
    sponsors = list(Sponsor.objects.filter(is_active=True).order_by('-amount_paid')[:5])
    top_players = list(PlayerProfile.objects.order_by('-best_score', '-games_played')[:5])
    ads = list(LocalAd.objects.filter(is_active=True)[:2])
    placements = list(
        AdPlacement.objects.filter(is_active=True, position='homepage')
        .select_related('ad', 'banner', 'campaign__sponsor')[:8]
    )
    categories = list(
        Category.objects.annotate(question_count=Count('questions'))
        .filter(question_count__gt=0)
        .order_by('name')[:8]
    )
    return Response({
        'hero': {
            'badge': 'Jwèt konesans konpetitif',
            'headline': 'Ou panse w entèlijan?',
            'subtitle': 'Defye zanmi w, reponn kesyon, monte nan classement epi genyen prim an goud.',
            'imageUrl': absolute_static_url(request, 'img/arena/hero-trophy-real.png'),
        },
        'stats': homepage_stats(tournaments),
        'featuredTournament': tournament_payload(tournaments[0], request) if tournaments else None,
        'tournaments': [tournament_payload(item, request) for item in tournaments],
        'leaderboard': [leaderboard_payload(profile, index) for index, profile in enumerate(top_players)],
        'sponsors': [sponsor_payload(sponsor, request) for sponsor in sponsors],
        'plans': [plan_payload(plan, index) for index, plan in enumerate(plans)],
        'categories': [category_payload(category) for category in categories],
        'ads': [
            {
                'id': ad.id,
                'title': ad.title,
                'description': ad.description,
                'advertiser': ad.advertiser,
                'link': ad.link,
                'imageUrl': request.build_absolute_uri(ad.image.url) if ad.image else '',
            }
            for ad in ads
        ],
        'adPlacements': [ad_placement_payload(placement, request) for placement in placements],
    })


@api_view(['GET'])
def tournaments(request):
    now = timezone.now()
    queryset = (
        Tournament.objects.filter(status__in=['open', 'upcoming', 'in_progress', 'completed'])
        .select_related('category')
        .prefetch_related('sponsors')
        .annotate(
            verified_participants=Count(
                'registrations',
                filter=Q(registrations__payment_verified=True),
            )
        )
        .order_by('date_event')
    )
    status = request.query_params.get('status')
    if status:
        queryset = queryset.filter(status=status)
    decorated = list(queryset[:24])
    for index, tournament in enumerate(decorated):
        decorate_home_tournament(tournament, index, now)
    return Response({'results': [tournament_payload(item, request) for item in decorated]})


@api_view(['GET'])
def tournament_detail(request, slug):
    tournament = get_object_or_404(
        Tournament.objects.select_related('category')
        .prefetch_related('sponsors')
        .annotate(
            verified_participants=Count(
                'registrations',
                filter=Q(registrations__payment_verified=True),
            )
        ),
        slug=slug,
    )
    decorate_home_tournament(tournament, 0, timezone.now())
    data = tournament_payload(tournament, request)
    data['sponsors'] = [sponsor_payload(sponsor, request) for sponsor in tournament.sponsors.all()]
    return Response(data)


@api_view(['GET'])
def leaderboard(request):
    profiles = PlayerProfile.objects.order_by('-best_score', '-games_played')[:20]
    return Response({'results': [leaderboard_payload(profile, index) for index, profile in enumerate(profiles)]})


@api_view(['GET'])
def player_profile(request, player_name):
    profile = get_object_or_404(PlayerProfile, player_name=player_name)
    return Response(player_profile_payload(profile, request))


@api_view(['GET'])
def sponsors(request):
    queryset = Sponsor.objects.filter(is_active=True).order_by('-amount_paid')
    return Response({'results': [sponsor_payload(sponsor, request) for sponsor in queryset]})


@api_view(['POST'])
def track_ad_event(request):
    placement_id = parse_int(request.data.get('placementId') or request.data.get('placement_id'))
    action = (request.data.get('action') or 'impression').strip()
    placement = get_object_or_404(
        AdPlacement.objects.select_related('ad', 'banner', 'campaign'),
        id=placement_id,
        is_active=True,
    )
    match_id = parse_int(request.data.get('matchId') or request.data.get('match_id'), 0)
    tournament_id = parse_int(request.data.get('tournamentId') or request.data.get('tournament_id'), 0)
    common = {
        'placement': placement,
        'user': request.user if request.user.is_authenticated else None,
        'match_id': match_id or None,
        'tournament_id': tournament_id or None,
        'ip_address': client_ip(request),
        'user_agent': request_user_agent(request),
    }
    if action == 'click':
        AdClick.objects.create(**common)
        if placement.ad:
            LocalAd.objects.filter(pk=placement.ad_id).update(clicks=F('clicks') + 1)
    else:
        AdImpression.objects.create(**common)
        if placement.ad:
            LocalAd.objects.filter(pk=placement.ad_id).update(impressions=F('impressions') + 1)

    return Response({'ok': True, 'action': action, 'placement': ad_placement_payload(placement, request)})


@api_view(['GET'])
def plans(request):
    queryset = SubscriptionPlan.objects.filter(is_active=True).order_by('price_per_month')
    return Response({'results': [plan_payload(plan, index) for index, plan in enumerate(queryset)]})
