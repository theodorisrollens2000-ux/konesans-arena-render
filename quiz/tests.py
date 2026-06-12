from datetime import timedelta
from decimal import Decimal
from unittest.mock import patch

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .models import (
    Category,
    AdClick,
    AdImpression,
    AdPlacement,
    AIGenerationLog,
    AuditLog,
    ContestAddon,
    ContestAddonSelection,
    CreditPurchase,
    FraudFlag,
    LeaderboardSnapshot,
    LedgerEntry,
    LocalAd,
    Match,
    MatchAnswerLog,
    MatchCreditPack,
    MatchParticipant,
    MatchSecurityEvent,
    OrganizerProfile,
    OrganizerSubscription,
    Payment,
    PlayerProfile,
    PlatformFee,
    PrivateRoom,
    PrizeDistribution,
    PrizePool,
    Question,
    QuizSession,
    Sponsor,
    SubscriptionPlan,
    Tournament,
    TournamentRegistration,
)
from .views import finalize_match_results, question_time_limit, timed_question_score


class KonesansFlowTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username='organizer', password='secret-pass')
        cls.profile = OrganizerProfile.objects.create(user=cls.user, phone='50911112222')
        cls.plan = SubscriptionPlan.objects.create(
            name='Starter',
            price_per_month=Decimal('50'),
            max_matches_per_month=5,
            max_participants_per_match=100,
            max_questions_per_match=20,
            description='Plan pou tests',
            is_active=True,
        )
        cls.pack = MatchCreditPack.objects.create(
            name='Ti Pak',
            matches_count=5,
            price=Decimal('50'),
            is_active=True,
        )
        cls.addon = ContestAddon.objects.create(
            code='logo',
            name='Logo',
            description='Ajoute logo',
            price=Decimal('25'),
            icon='+',
            is_active=True,
        )
        now = timezone.now()
        cls.tournament = Tournament.objects.create(
            title='Konesans Battle Test',
            slug='konesans-battle-test',
            description='Tounwa test pou enskripsyon.',
            entry_fee=Decimal('50'),
            max_participants=10,
            prize_1st=Decimal('500'),
            prize_2nd=Decimal('300'),
            prize_3rd=Decimal('150'),
            total_questions=20,
            time_per_question=30,
            date_open=now - timedelta(hours=1),
            date_close=now + timedelta(days=1),
            date_event=now + timedelta(days=2),
            status='open',
        )
        cls.sponsor = Sponsor.objects.create(
            name='DigiSchool Ayiti',
            tier='principal',
            amount_paid=Decimal('5000'),
            is_active=True,
        )
        cls.tournament.sponsors.add(cls.sponsor)
        PlayerProfile.objects.create(player_name='Jean', best_score=19, games_played=2)

    def login(self):
        self.client.login(username='organizer', password='secret-pass')

    def test_login_respects_next_flow(self):
        next_url = reverse('dashboard')
        response = self.client.post(
            f"{reverse('login')}?next={next_url}",
            {'username': 'organizer', 'password': 'secret-pass', 'next': next_url},
        )

        self.assertRedirects(response, next_url)

    def test_register_respects_safe_next_flow_and_creates_profile(self):
        next_url = reverse('buy_credits')
        response = self.client.post(
            f"{reverse('register')}?next={next_url}",
            {
                'username': 'new-organizer',
                'phone': '50933334444',
                'password': 'new-secret',
                'password2': 'new-secret',
                'next': next_url,
            },
        )

        self.assertRedirects(response, next_url)
        user = User.objects.get(username='new-organizer')
        self.assertTrue(hasattr(user, 'organizer_profile'))
        self.assertEqual(user.organizer_profile.phone, '50933334444')

    def test_register_rejects_unsafe_next_url(self):
        response = self.client.post(
            f"{reverse('register')}?next=https://example.com/steal",
            {
                'username': 'safe-organizer',
                'phone': '50955556666',
                'password': 'new-secret',
                'password2': 'new-secret',
                'next': 'https://example.com/steal',
            },
        )

        self.assertRedirects(response, reverse('dashboard'))

    def test_login_and_register_pages_preserve_next_links(self):
        next_url = reverse('create_match')

        login_response = self.client.get(f"{reverse('login')}?next={next_url}")
        self.assertContains(login_response, f'value="{next_url}"')
        self.assertContains(login_response, f'next={next_url}')

        register_response = self.client.get(f"{reverse('register')}?next={next_url}")
        self.assertContains(register_response, f'value="{next_url}"')
        self.assertContains(register_response, f'next={next_url}')

    def test_protected_pages_redirect_guests_to_login_with_next(self):
        protected_paths = [
            reverse('dashboard'),
            reverse('buy_credits'),
            reverse('create_match'),
            reverse('subscribe', args=[self.plan.id]),
        ]

        for path in protected_paths:
            with self.subTest(path=path):
                response = self.client.get(path)
                self.assertRedirects(response, f"{reverse('login')}?next={path}")

    def test_authenticated_protected_pages_render_or_redirect_as_expected(self):
        self.login()

        self.assertEqual(self.client.get(reverse('dashboard')).status_code, 200)
        self.assertEqual(self.client.get(reverse('buy_credits')).status_code, 200)
        self.assertEqual(self.client.get(reverse('subscribe', args=[self.plan.id])).status_code, 200)

        response = self.client.get(reverse('create_match'))
        self.assertRedirects(response, reverse('dashboard'))

        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        response = self.client.get(reverse('create_match'))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Kreye yon konkou')

    def test_tournament_registration_creates_registration_payment_and_session(self):
        response = self.client.post(
            reverse('tournament_register', args=[self.tournament.slug]),
            {
                'player_name': 'Jean',
                'phone': '50977778888',
                'payment_method': 'moncash',
                'payment_reference': 'TX-123',
            },
        )

        registration = TournamentRegistration.objects.get(tournament=self.tournament, player_name='Jean')
        self.assertRedirects(
            response,
            reverse('tournament_payment_confirmation', args=[self.tournament.slug, registration.id]),
        )
        payment = Payment.objects.get(tournament=self.tournament, player_name='Jean')
        self.assertEqual(payment.amount, self.tournament.entry_fee)
        self.assertEqual(payment.reference, 'TX-123')
        self.assertEqual(payment.checkout_url, '')
        self.assertEqual(payment.gateway_order_id, '')
        self.assertEqual(self.client.session['tournament_reg_id'], registration.id)
        self.assertEqual(self.client.session['tournament_slug'], self.tournament.slug)

    def test_home_api_returns_dynamic_homepage_payload(self):
        response = self.client.get('/api/home/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertIn('hero', payload)
        self.assertEqual(payload['featuredTournament']['title'], self.tournament.title)
        self.assertEqual(payload['featuredTournament']['organizer'], self.sponsor.name)
        self.assertEqual(payload['tournaments'][0]['entryFeeLabel'], '50 G')
        self.assertEqual(payload['leaderboard'][0]['name'], 'Jean')
        self.assertEqual(payload['sponsors'][0]['tierLabel'], 'Sponsor prensipal')
        self.assertNotIn('5000', payload['sponsors'][0]['tierLabel'])
        self.assertTrue(payload['plans'])

    def test_ad_tracking_records_impressions_and_clicks(self):
        ad = LocalAd.objects.create(
            title='Formation Enfòmatik',
            description='Aprann HTML, CSS, Python ak Django.',
            advertiser='KAFE PWO',
            link='https://example.com',
            is_active=True,
        )
        placement = AdPlacement.objects.create(ad=ad, position='homepage', is_active=True)

        impression_response = self.client.post(
            '/api/ads/track/',
            {'placementId': placement.id, 'action': 'impression'},
            content_type='application/json',
        )
        click_response = self.client.post(
            '/api/ads/track/',
            {'placementId': placement.id, 'action': 'click'},
            content_type='application/json',
        )

        self.assertEqual(impression_response.status_code, 200)
        self.assertEqual(click_response.status_code, 200)
        self.assertEqual(AdImpression.objects.filter(placement=placement).count(), 1)
        self.assertEqual(AdClick.objects.filter(placement=placement).count(), 1)
        ad.refresh_from_db()
        self.assertEqual(ad.impressions, 1)
        self.assertEqual(ad.clicks, 1)

    def test_player_profile_api_returns_activity_payload(self):
        quiz_session = QuizSession.objects.create(
            player_name='Jean',
            score=42,
            total_questions=100,
            completed=True,
        )
        tournament_registration = TournamentRegistration.objects.create(
            tournament=self.tournament,
            player_name='Jean',
            payment_verified=True,
            score=77,
            total_questions=100,
        )
        match = Match.objects.create(
            organizer=self.profile,
            title='Profile Match',
            slug='profile-match',
            scheduled_at=timezone.now() + timedelta(hours=1),
            total_questions=3,
            time_per_question=20,
            entry_fee=Decimal('0'),
            status='completed',
        )
        MatchParticipant.objects.create(
            match=match,
            player_name='Jean',
            status='approved',
            score=88,
            total_questions=100,
            time_taken_seconds=124,
        )

        response = self.client.get('/api/players/Jean/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['name'], 'Jean')
        self.assertEqual(payload['recentQuizzes'][0]['id'], quiz_session.id)
        self.assertEqual(payload['tournaments'][0]['id'], tournament_registration.id)
        self.assertEqual(payload['matches'][0]['timeFormatted'], '2m 4s')

    def test_question_score_rewards_speed_and_question_points(self):
        category = Category.objects.create(name='Test', slug='test')
        question = Question.objects.create(
            category=category,
            text='Ki kapital Ayiti?',
            option_a='Pòtoprens',
            option_b='Jakmèl',
            option_c='Okap',
            option_d='Gonayiv',
            correct_answer='a',
            difficulty='difisil',
            points=100,
        )

        fast_score = timed_question_score(question, True, elapsed_seconds=2, time_limit=30)
        slow_score = timed_question_score(question, True, elapsed_seconds=5, time_limit=30)

        self.assertGreater(fast_score, slow_score)
        self.assertEqual(timed_question_score(question, False, elapsed_seconds=2, time_limit=30), 0)
        self.assertEqual(timed_question_score(question, True, elapsed_seconds=30, time_limit=30), 50)
        self.assertEqual(question_time_limit(question, fallback=30), 60)

        question.points = 20
        question.difficulty = 'fasil'
        self.assertEqual(question_time_limit(question, fallback=30), 20)

    def test_practice_flow_keeps_scores_out_of_official_leaderboard(self):
        category = Category.objects.create(name='Pratik', slug='pratik')
        for index in range(10):
            Question.objects.create(
                category=category,
                text=f'Kesyon pratik {index + 1}?',
                option_a='Bon repons',
                option_b='Move repons',
                option_c='Move repons',
                option_d='Move repons',
                correct_answer='a',
                difficulty='fasil',
                points=20,
            )

        options_response = self.client.get('/api/practice/options/?playerName=PracticeOnly')
        start_response = self.client.post(
            '/api/practice/start/',
            {'playerName': 'PracticeOnly', 'categoryId': category.id},
            content_type='application/json',
        )

        self.assertEqual(options_response.status_code, 200)
        self.assertEqual(start_response.status_code, 201)
        payload = start_response.json()
        self.assertEqual(payload['total'], 10)
        self.assertFalse(payload['countsForLeaderboard'])

        session_id = payload['sessionId']
        question = payload['question']
        final_payload = None
        for _ in range(10):
            answer_response = self.client.post(
                f'/api/practice/{session_id}/answer/',
                {'questionId': question['id'], 'answer': 'a'},
                content_type='application/json',
            )
            self.assertEqual(answer_response.status_code, 200)
            final_payload = answer_response.json()
            if final_payload['done']:
                break
            question = final_payload['nextQuestion']

        self.assertIsNotNone(final_payload)
        self.assertTrue(final_payload['done'])
        self.assertEqual(final_payload['status'], 'completed')
        self.assertEqual(QuizSession.objects.get(session_id=session_id).answers.count(), 10)
        self.assertFalse(PlayerProfile.objects.filter(player_name='PracticeOnly').exists())

        history_response = self.client.get('/api/practice/history/?playerName=PracticeOnly')
        leaderboard_response = self.client.get('/api/leaderboard/')

        self.assertEqual(history_response.status_code, 200)
        self.assertEqual(history_response.json()['attempts'], 1)
        self.assertFalse(history_response.json()['countsForLeaderboard'])
        leaderboard_names = [item['name'] for item in leaderboard_response.json()['results']]
        self.assertNotIn('PracticeOnly', leaderboard_names)

    def test_jwt_register_login_me_and_logout_flow(self):
        register_response = self.client.post(
            '/api/auth/register/',
            {
                'username': 'next-organizer',
                'email': 'next@example.com',
                'phone': '50911110000',
                'password': 'secret123',
                'password2': 'secret123',
            },
            content_type='application/json',
        )

        self.assertEqual(register_response.status_code, 201)
        register_payload = register_response.json()
        self.assertIn('access', register_payload)
        self.assertIn('refresh', register_payload)
        self.assertEqual(register_payload['user']['username'], 'next-organizer')
        self.assertEqual(register_payload['user']['organizerProfile']['phone'], '50911110000')

        me_response = self.client.get(
            '/api/auth/me/',
            HTTP_AUTHORIZATION=f"Bearer {register_payload['access']}",
        )
        self.assertEqual(me_response.status_code, 200)
        self.assertEqual(me_response.json()['user']['username'], 'next-organizer')

        logout_response = self.client.post(
            '/api/auth/logout/',
            {'refresh': register_payload['refresh']},
            content_type='application/json',
        )
        self.assertEqual(logout_response.status_code, 200)

        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'next-organizer', 'password': 'secret123'},
            content_type='application/json',
        )
        self.assertEqual(login_response.status_code, 200)
        self.assertIn('access', login_response.json())

    def test_jwt_login_rejects_bad_credentials(self):
        response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'wrong-pass'},
            content_type='application/json',
        )

        self.assertEqual(response.status_code, 401)

    def test_dashboard_api_requires_jwt_auth(self):
        response = self.client.get('/api/dashboard/')

        self.assertEqual(response.status_code, 401)

    def test_dashboard_api_returns_organizer_data(self):
        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        match = Match.objects.create(
            organizer=self.profile,
            title='Dashboard Match',
            description='Match pou API dashboard.',
            max_participants=50,
            scheduled_at=timezone.now() + timedelta(days=1),
            total_questions=10,
            entry_fee=Decimal('25'),
            status='pending',
        )
        MatchParticipant.objects.create(match=match, player_name='Ruth', status='approved')
        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']

        response = self.client.get('/api/dashboard/', HTTP_AUTHORIZATION=f'Bearer {token}')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['user']['username'], 'organizer')
        self.assertEqual(payload['subscription']['planName'], self.plan.name)
        self.assertEqual(payload['stats']['totalMatches'], 1)
        self.assertEqual(payload['stats']['totalParticipants'], 1)
        self.assertEqual(payload['matches'][0]['title'], 'Dashboard Match')
        self.assertIn('createMatchUrl', payload['actions'])

    def test_ceo_dashboard_requires_staff_access(self):
        guest_response = self.client.get('/api/ceo/dashboard/')
        self.assertEqual(guest_response.status_code, 401)

        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']
        organizer_response = self.client.get('/api/ceo/dashboard/', HTTP_AUTHORIZATION=f'Bearer {token}')
        self.assertEqual(organizer_response.status_code, 403)

        staff_user = User.objects.create_user(username='ceo-admin', password='secret-pass', is_staff=True)
        staff_login = self.client.post(
            '/api/auth/login/',
            {'username': 'ceo-admin', 'password': 'secret-pass'},
            content_type='application/json',
        )
        staff_token = staff_login.json()['access']
        staff_response = self.client.get('/api/ceo/dashboard/', HTTP_AUTHORIZATION=f'Bearer {staff_token}')

        self.assertEqual(staff_response.status_code, 200)
        payload = staff_response.json()
        self.assertTrue(payload['system']['staffOnlyApi'])
        self.assertFalse(payload['system']['publicLinks'])
        self.assertIn('pendingPayments', payload)

    def test_ceo_payment_action_verifies_payment_and_registration(self):
        staff_user = User.objects.create_user(username='ceo-payments', password='secret-pass', is_staff=True)
        registration = TournamentRegistration.objects.create(
            tournament=self.tournament,
            player_name='CEO Player',
            phone='50922221111',
            payment_method='moncash',
            payment_reference='',
        )
        payment = Payment.objects.create(
            player_name='CEO Player',
            phone='50922221111',
            amount=self.tournament.entry_fee,
            method='moncash',
            reference='CEO-TX-1',
            tournament=self.tournament,
            status='pending',
        )
        staff_login = self.client.post(
            '/api/auth/login/',
            {'username': 'ceo-payments', 'password': 'secret-pass'},
            content_type='application/json',
        )
        staff_token = staff_login.json()['access']

        response = self.client.post(
            f'/api/ceo/payments/payment/{payment.id}/',
            {'action': 'verify'},
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {staff_token}',
        )

        self.assertEqual(response.status_code, 200)
        payment.refresh_from_db()
        registration.refresh_from_db()
        self.assertEqual(payment.status, 'verified')
        self.assertTrue(registration.payment_verified)
        self.assertEqual(registration.payment_reference, 'CEO-TX-1')
        self.assertTrue(
            AuditLog.objects.filter(actor=staff_user, action='ceo_payment_verify', target_id=str(payment.id)).exists()
        )

    def test_create_match_options_api_requires_auth(self):
        response = self.client.get('/api/matches/options/')

        self.assertEqual(response.status_code, 401)

    def test_create_match_api_creates_match_and_uses_credit_for_paid_match(self):
        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        self.profile.credit_balance = 2
        self.profile.save(update_fields=['credit_balance'])
        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']

        response = self.client.post(
            '/api/matches/',
            {
                'title': 'API Match Premium',
                'description': 'Kreye depi Next frontend.',
                'maxParticipants': 50,
                'scheduledAt': (timezone.now() + timedelta(days=1)).isoformat(),
                'totalQuestions': 10,
                'timePerQuestion': 30,
                'entryFee': '25',
                'firstPrizePct': '50',
                'secondPrizePct': '30',
                'thirdPrizePct': '15',
                'theme': 'general',
            },
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(response.status_code, 201)
        match = Match.objects.get(title='API Match Premium')
        self.assertEqual(match.status, 'pending')
        self.assertIn('Pi gwo nòt la genyen', match.rules)
        self.assertIn('Frè antre a se 25 G', match.rules)
        self.profile.refresh_from_db()
        self.assertEqual(self.profile.credit_balance, 1)
        self.assertEqual(self.profile.total_matches_created, 1)
        self.assertEqual(response.json()['match']['title'], 'API Match Premium')

    def test_question_assistant_creates_generated_match_questions(self):
        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']
        assistant_response = self.client.post(
            '/api/matches/question-assistant/',
            {'topic': 'Istwa Ayiti', 'count': 4, 'level': 'mixed'},
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(assistant_response.status_code, 200)
        draft_questions = assistant_response.json()['questions']
        self.assertEqual(len(draft_questions), 4)
        self.assertIn(draft_questions[0]['points'], [20, 30, 50, 100])
        self.assertTrue(AIGenerationLog.objects.filter(user=self.user, topic='Istwa Ayiti').exists())

        create_response = self.client.post(
            '/api/matches/',
            {
                'title': 'AI Draft Match',
                'description': 'Kesyon draft.',
                'maxParticipants': 20,
                'scheduledAt': (timezone.now() + timedelta(days=1)).isoformat(),
                'totalQuestions': 4,
                'timePerQuestion': assistant_response.json()['recommendedTimePerQuestion'],
                'quizDurationMinutes': assistant_response.json()['recommendedQuizDurationMinutes'],
                'entryFee': '0',
                'firstPrizePct': '50',
                'secondPrizePct': '30',
                'thirdPrizePct': '15',
                'theme': 'general',
                'generatedQuestions': draft_questions,
            },
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(create_response.status_code, 201)
        match = Match.objects.get(title='AI Draft Match')
        self.assertTrue(match.frozen_question_ids)
        self.assertEqual(len(match.frozen_question_ids.split(',')), 4)
        self.assertEqual(Question.objects.filter(id__in=match.frozen_question_ids.split(',')).count(), 4)

    def test_create_match_api_rejects_plan_limit(self):
        small_plan = SubscriptionPlan.objects.create(
            name='Tiny',
            price_per_month=Decimal('10'),
            max_matches_per_month=1,
            max_participants_per_match=5,
            max_questions_per_match=5,
            is_active=True,
        )
        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=small_plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']

        response = self.client.post(
            '/api/matches/',
            {
                'title': 'Too Big',
                'maxParticipants': 6,
                'scheduledAt': (timezone.now() + timedelta(days=1)).isoformat(),
                'totalQuestions': 5,
                'firstPrizePct': '50',
                'secondPrizePct': '30',
                'thirdPrizePct': '15',
            },
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(response.status_code, 400)
        self.assertIn('patisipan', response.json()['detail'])

    def test_manage_match_api_returns_participants_and_allows_approval(self):
        OrganizerSubscription.objects.create(
            organizer=self.profile,
            plan=self.plan,
            end_date=timezone.now() + timedelta(days=30),
            payment_verified=True,
        )
        match = Match.objects.create(
            organizer=self.profile,
            title='Managed API Match',
            description='Pou paj Next manage la.',
            max_participants=50,
            scheduled_at=timezone.now() + timedelta(days=1),
            total_questions=10,
            entry_fee=Decimal('0'),
            status='pending',
        )
        participant = MatchParticipant.objects.create(
            match=match,
            player_name='Ruth',
            email='ruth@example.com',
            status='pending',
        )
        login_response = self.client.post(
            '/api/auth/login/',
            {'username': 'organizer', 'password': 'secret-pass'},
            content_type='application/json',
        )
        token = login_response.json()['access']

        detail_response = self.client.get(
            f'/api/matches/{match.slug}/manage/',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )
        approve_response = self.client.post(
            f'/api/matches/{match.slug}/participants/{participant.id}/',
            {'action': 'approve'},
            content_type='application/json',
            HTTP_AUTHORIZATION=f'Bearer {token}',
        )

        self.assertEqual(detail_response.status_code, 200)
        self.assertEqual(detail_response.json()['participants'][0]['playerName'], 'Ruth')
        self.assertEqual(approve_response.status_code, 200)
        participant.refresh_from_db()
        self.assertEqual(participant.status, 'approved')

    def test_public_match_api_registers_player(self):
        match = Match.objects.create(
            organizer=self.profile,
            title='Public Join Match',
            description='Pou paj piblik Next la.',
            max_participants=50,
            scheduled_at=timezone.now() + timedelta(days=1),
            total_questions=10,
            entry_fee=Decimal('25'),
            status='pending',
        )

        detail_response = self.client.get(f'/api/matches/{match.slug}/public/')
        join_response = self.client.post(
            f'/api/matches/{match.slug}/public/',
            {
                'playerName': 'Jean',
                'phone': '50977778888',
                'email': 'jean@example.com',
            },
            content_type='application/json',
        )
        duplicate_response = self.client.post(
            f'/api/matches/{match.slug}/public/',
            {'playerName': 'Jean'},
            content_type='application/json',
        )

        self.assertEqual(detail_response.status_code, 200)
        self.assertTrue(detail_response.json()['canRegister'])
        self.assertEqual(join_response.status_code, 201)
        participant = MatchParticipant.objects.get(match=match, player_name='Jean')
        self.assertEqual(participant.status, 'pending')
        self.assertTrue(join_response.json()['registered'])
        self.assertIn('/matches/', join_response.json()['confirmationUrl'])
        self.assertEqual(duplicate_response.status_code, 400)

    def test_player_match_next_api_runs_quiz_and_result_flow(self):
        category = Category.objects.create(name='Next Quiz', slug='next-quiz')
        question_one = Question.objects.create(
            category=category,
            text='Ki kapital Ayiti?',
            option_a='Pòtoprens',
            option_b='Okap',
            option_c='Jakmèl',
            option_d='Gonayiv',
            correct_answer='a',
            difficulty='fasil',
            points=20,
        )
        question_two = Question.objects.create(
            category=category,
            text='Konbyen koulè ki sou drapo Ayiti a?',
            option_a='1',
            option_b='2',
            option_c='3',
            option_d='4',
            correct_answer='b',
            difficulty='mwayen',
            points=30,
        )
        match = Match.objects.create(
            organizer=self.profile,
            title='Next Player Flow',
            description='Flow Next pou jwè yo.',
            category=category,
            max_participants=10,
            scheduled_at=timezone.now() - timedelta(minutes=1),
            total_questions=2,
            time_per_question=30,
            quiz_duration_minutes=10,
            results_delay_minutes=0,
            entry_fee=Decimal('50'),
            status='in_progress',
            frozen_question_ids=f'{question_one.id},{question_two.id}',
            shuffle_questions=False,
        )
        participant = MatchParticipant.objects.create(
            match=match,
            player_name='Mona',
            status='approved',
        )

        play_lookup = self.client.post(
            f'/api/matches/{match.slug}/public/',
            {'action': 'play', 'playerName': 'Mona'},
            content_type='application/json',
        )
        start_response = self.client.post(
            f'/api/matches/{match.slug}/players/{participant.token}/start/',
            {},
            content_type='application/json',
        )
        first_answer = self.client.post(
            f'/api/matches/{match.slug}/players/{participant.token}/answer/',
            {'questionId': question_one.id, 'answer': 'a'},
            content_type='application/json',
        )
        replay_answer = self.client.post(
            f'/api/matches/{match.slug}/players/{participant.token}/answer/',
            {'questionId': question_one.id, 'answer': 'a'},
            content_type='application/json',
        )
        security_event = self.client.post(
            f'/api/matches/{match.slug}/players/{participant.token}/security-event/',
            {'eventType': 'visibility_hidden', 'detail': {'source': 'test'}},
            content_type='application/json',
        )
        second_answer = self.client.post(
            f'/api/matches/{match.slug}/players/{participant.token}/answer/',
            {'questionId': question_two.id, 'answer': 'c'},
            content_type='application/json',
        )
        result_response = self.client.get(
            f'/api/matches/{match.slug}/players/{participant.token}/result/',
        )

        self.assertEqual(play_lookup.status_code, 200)
        self.assertIn('/play/matches/', play_lookup.json()['redirectUrl'])
        self.assertEqual(start_response.status_code, 200)
        self.assertEqual(start_response.json()['question']['id'], question_one.id)
        self.assertEqual(start_response.json()['maxScore'], 50)
        self.assertEqual(first_answer.status_code, 200)
        self.assertFalse(first_answer.json()['done'])
        self.assertEqual(first_answer.json()['nextQuestion']['id'], question_two.id)
        self.assertEqual(replay_answer.status_code, 400)
        self.assertEqual(security_event.status_code, 200)
        self.assertEqual(second_answer.status_code, 200)
        self.assertTrue(second_answer.json()['done'])
        self.assertIn('/results/matches/', second_answer.json()['redirectUrl'])
        participant.refresh_from_db()
        self.assertTrue(participant.attempt_locked)
        self.assertIsNotNone(participant.score)
        self.assertEqual(participant.total_questions, 50)
        self.assertEqual(MatchAnswerLog.objects.filter(participant=participant).count(), 2)
        self.assertTrue(MatchSecurityEvent.objects.filter(participant=participant, event_type='visibility_hidden').exists())
        self.assertTrue(MatchSecurityEvent.objects.filter(participant=participant, event_type='wrong_question_replay').exists())
        self.assertTrue(FraudFlag.objects.filter(participant=participant, flag_type='visibility_hidden').exists())
        self.assertTrue(FraudFlag.objects.filter(participant=participant, flag_type='wrong_question_replay').exists())
        self.assertEqual(result_response.status_code, 200)
        self.assertEqual(result_response.json()['participant']['playerName'], 'Mona')
        self.assertEqual(result_response.json()['ranking'][0]['playerName'], 'Mona')

    def test_finalize_match_results_splits_prize_pool_after_match(self):
        match = Match.objects.create(
            organizer=self.profile,
            title='Prize Split Match',
            description='Match pou teste distribisyon lajan.',
            max_participants=10,
            scheduled_at=timezone.now() - timedelta(hours=1),
            total_questions=10,
            quiz_duration_minutes=10,
            results_delay_minutes=0,
            entry_fee=Decimal('100'),
            first_prize_pct=Decimal('50'),
            second_prize_pct=Decimal('30'),
            third_prize_pct=Decimal('15'),
            platform_fee_pct=Decimal('5'),
            status='in_progress',
        )
        players = [
            ('Jean', 920, 120),
            ('Ruth', 900, 110),
            ('Carl', 900, 140),
            ('Mona', 700, 90),
        ]
        for name, score, seconds in players:
            MatchParticipant.objects.create(
                match=match,
                player_name=name,
                status='approved',
                score=score,
                total_questions=1000,
                time_taken_seconds=seconds,
                played_at=timezone.now(),
            )

        ranked = finalize_match_results(match)

        self.assertEqual([p.player_name for p in ranked], ['Jean', 'Ruth', 'Carl', 'Mona'])
        match.refresh_from_db()
        self.assertEqual(match.status, 'completed')
        self.assertEqual(match.revenue.total_collected, Decimal('400.00'))
        self.assertEqual(match.revenue.platform_fee_amount, Decimal('20.00'))
        self.assertEqual(match.revenue.organizer_net, Decimal('0.00'))

        prizes = {
            p.player_name: (p.position, p.prize_won)
            for p in MatchParticipant.objects.filter(match=match)
        }
        self.assertEqual(prizes['Jean'], (1, Decimal('200.00')))
        self.assertEqual(prizes['Ruth'], (2, Decimal('120.00')))
        self.assertEqual(prizes['Carl'], (3, Decimal('60.00')))
        self.assertEqual(prizes['Mona'], (4, Decimal('0.00')))
        self.assertEqual(PlayerProfile.objects.get(player_name='Jean').total_earnings, Decimal('200.00'))
        self.assertTrue(PrizePool.objects.filter(match=match, total_collected=Decimal('400.00')).exists())
        self.assertEqual(LedgerEntry.objects.filter(match=match, entry_type='ENTRY_FEE').count(), 4)
        self.assertEqual(LedgerEntry.objects.filter(match=match, entry_type='PRIZE_DISTRIBUTION').count(), 3)
        self.assertTrue(PlatformFee.objects.filter(match=match, amount=Decimal('20.00')).exists())
        self.assertEqual(PrizeDistribution.objects.filter(prize_pool__match=match).count(), 3)
        self.assertTrue(LeaderboardSnapshot.objects.filter(match=match, is_final=True).exists())

    def test_tournament_detail_api_returns_one_tournament(self):
        response = self.client.get(f'/api/tournaments/{self.tournament.slug}/')

        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(payload['slug'], self.tournament.slug)
        self.assertEqual(payload['statusLabel'], 'Enskripsyon ouvè')
        self.assertEqual(payload['sponsors'][0]['name'], self.sponsor.name)

    def test_tournament_registration_requires_name_and_phone(self):
        response = self.client.post(
            reverse('tournament_register', args=[self.tournament.slug]),
            {'player_name': '', 'phone': '', 'payment_method': 'moncash'},
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Antre non w ak nimewo telefon w.')
        self.assertFalse(TournamentRegistration.objects.filter(tournament=self.tournament).exists())
        self.assertFalse(Payment.objects.filter(tournament=self.tournament).exists())

    def test_private_room_create_addons_and_payment_flow(self):
        response = self.client.post(
            reverse('room_create'),
            {
                'creator_name': 'Ruth',
                'name': 'Room Konesans Test',
                'plan_type': 'standard',
                'category': '',
                'access_code': 'ABC123',
            },
        )

        room = PrivateRoom.objects.get(name='Room Konesans Test')
        self.assertRedirects(response, reverse('room_addons', args=[room.room_id]))
        self.assertEqual(self.client.session['pending_room_id'], room.room_id)
        self.assertEqual(room.price, Decimal('100'))
        self.assertEqual(room.max_members, 50)
        self.assertEqual(room.total_questions, 20)

        response = self.client.post(reverse('room_addons', args=[room.room_id]), {'addons': [str(self.addon.id)]})
        self.assertRedirects(response, reverse('room_payment', args=[room.room_id]))
        self.assertTrue(ContestAddonSelection.objects.filter(room=room, addon=self.addon).exists())

        response = self.client.post(
            reverse('room_payment', args=[room.room_id]),
            {
                'payment_method': 'natcash',
                'phone': '50988889999',
                'payment_reference': 'ROOM-TX-456',
            },
        )
        self.assertRedirects(response, reverse('room_play_setup', args=[room.room_id]))
        payment = Payment.objects.get(private_room=room)
        self.assertEqual(payment.amount, Decimal('125'))
        self.assertEqual(payment.method, 'natcash')
        self.assertEqual(payment.reference, 'ROOM-TX-456')

    def test_moncash_return_marks_payment_and_registration_verified(self):
        registration = TournamentRegistration.objects.create(
            tournament=self.tournament,
            player_name='MonCash Player',
            phone='50922223333',
            payment_method='moncash',
            payment_reference='',
        )
        payment = Payment.objects.create(
            player_name='MonCash Player',
            phone='50922223333',
            amount=self.tournament.entry_fee,
            method='moncash',
            tournament=self.tournament,
            gateway_order_id='ORDER-123',
        )

        def fake_verify(payment_to_verify):
            payment_to_verify.status = 'verified'
            payment_to_verify.gateway_transaction_id = 'TX-MONCASH-OK'
            payment_to_verify.verified_at = timezone.now()
            payment_to_verify.save(update_fields=['status', 'gateway_transaction_id', 'verified_at'])

        with patch('quiz.views.verify_moncash_payment', side_effect=fake_verify):
            response = self.client.get(reverse('moncash_return', args=['ORDER-123']))

        self.assertRedirects(
            response,
            reverse('tournament_payment_confirmation', args=[self.tournament.slug, registration.id]),
        )
        payment.refresh_from_db()
        registration.refresh_from_db()
        self.assertEqual(payment.status, 'verified')
        self.assertTrue(registration.payment_verified)
        self.assertEqual(registration.payment_reference, 'TX-MONCASH-OK')

    def test_join_match_registration_creates_pending_participant_and_unique_link(self):
        match = Match.objects.create(
            organizer=self.profile,
            title='Room Match Test',
            scheduled_at=timezone.now() + timedelta(hours=2),
            max_participants=10,
            total_questions=10,
            quiz_duration_minutes=15,
            results_delay_minutes=5,
            status='pending',
        )

        response = self.client.post(
            reverse('join_match', args=[match.slug]),
            {
                'action': 'register',
                'player_name': 'Carl',
                'email': 'carl@example.com',
                'phone': '50999990000',
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'W enskri!')
        participant = MatchParticipant.objects.get(match=match, player_name='Carl')
        self.assertEqual(participant.status, 'pending')
        self.assertEqual(participant.email, 'carl@example.com')
        self.assertIn(reverse('play_match_token', args=[match.slug, participant.token]), participant.unique_play_link)
