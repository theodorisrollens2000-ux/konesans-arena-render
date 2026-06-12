from datetime import timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand
from django.utils import timezone

from quiz.models import (
    Category,
    ContestAddon,
    ContestAddonSelection,
    Match,
    MatchParticipant,
    OrganizerProfile,
    OrganizerSubscription,
    PrivateRoom,
    PrivateRoomScore,
    Question,
    Sponsor,
    SubscriptionPlan,
    Tournament,
    TournamentRegistration,
)


DEMO_QUESTIONS = [
    ('Ki kapital Ayiti?', 'Pòtoprens', 'Okap', 'Jakmèl', 'Gonayiv', 'a'),
    ('Ki lang ofisyèl Ayiti yo?', 'Kreyòl ak franse', 'Kreyòl sèlman', 'Angle ak franse', 'Panyòl ak kreyòl', 'a'),
    ('Ki koulè drapo Ayiti a?', 'Ble ak wouj', 'Vèt ak jòn', 'Nwa ak blan', 'Ble ak jòn', 'a'),
    ('Ki lajan ofisyèl Ayiti?', 'Goud', 'Dola', 'Peso', 'Ero', 'a'),
    ('Ki jou fèt endepandans Ayiti?', '1 Janvye', '18 Me', '7 Fevriye', '2 Janvye', 'a'),
    ('Ki vil yo rele kapital nò a?', 'Okap', 'Leyogàn', 'Okay', 'Mibalè', 'a'),
    ('Konbyen depatman Ayiti genyen?', '10', '8', '12', '6', 'a'),
    ('Ki senbòl ki nan mitan drapo Ayiti?', 'Palmiye ak zam', 'Yon zetwal', 'Yon solèy', 'Yon lyon', 'a'),
    ('Ki mwa fèt drapo Ayiti selebre?', 'Me', 'Janvye', 'Jiyè', 'Desanm', 'a'),
    ('Ki peyi ki pataje zile a ak Ayiti?', 'Repiblik Dominikèn', 'Kiba', 'Jamayik', 'Bahamas', 'a'),
]


class Command(BaseCommand):
    help = 'Seed demo match and private room data for local visual testing.'

    def handle(self, *args, **options):
        now = timezone.now()
        category, _ = Category.objects.update_or_create(
            slug='kilti-jeneral-demo',
            defaults={
                'name': 'Kilti Jeneral Demo',
                'description': 'Kesyon demo pou teste match ak room yo.',
                'icon': '📚',
            },
        )
        sport, _ = Category.objects.update_or_create(
            slug='sport-demo',
            defaults={'name': 'Sport Demo', 'description': 'Kesyon sport pou demo.', 'icon': '⚽'},
        )
        bible, _ = Category.objects.update_or_create(
            slug='bible-demo',
            defaults={'name': 'Bible Demo', 'description': 'Kesyon biblik pou demo.', 'icon': '📖'},
        )
        battle, _ = Category.objects.update_or_create(
            slug='battle-demo',
            defaults={'name': 'Konesans Battle Demo', 'description': 'Gwo tounwa demo.', 'icon': '🏆'},
        )

        for text, option_a, option_b, option_c, option_d, correct_answer in DEMO_QUESTIONS:
            defaults = {
                'option_a': option_a,
                'option_b': option_b,
                'option_c': option_c,
                'option_d': option_d,
                'correct_answer': correct_answer,
                'difficulty': 'mwayen',
            }
            updated = Question.objects.filter(text=text, category=category).update(**defaults)
            if not updated:
                Question.objects.create(text=text, category=category, **defaults)

        user, _ = User.objects.get_or_create(username='demo-organizer')
        user.set_password('demo12345')
        user.save()
        organizer, _ = OrganizerProfile.objects.update_or_create(
            user=user,
            defaults={
                'phone': '509 3400 0000',
                'credit_balance': 5,
                'average_rating': 4.8,
                'total_ratings': 12,
            },
        )
        demo_plan, _ = SubscriptionPlan.objects.update_or_create(
            name='Demo Premium',
            defaults={
                'price_per_month': Decimal('0'),
                'max_matches_per_month': 50,
                'max_participants_per_match': 500,
                'max_questions_per_match': 20,
                'timer_customizable': True,
                'import_excel': True,
                'collect_email_phone': True,
                'public_ranking': True,
                'export_results': True,
                'organizer_logo': True,
                'question_bank': True,
                'random_questions': True,
                'anti_cheat': True,
                'sponsor_page': True,
                'winner_certificate': True,
                'pdf_report': True,
                'stats_dashboard': True,
                'priority_support': True,
                'description': 'Plan demo pou teste kreyasyon match.',
                'is_active': True,
            },
        )
        OrganizerSubscription.objects.update_or_create(
            organizer=organizer,
            plan=demo_plan,
            defaults={
                'end_date': now + timedelta(days=30),
                'payment_verified': True,
            },
        )

        public_user, _ = User.objects.get_or_create(username='organizer-demo')
        public_user.set_password('OrganizerDemo2026!')
        public_user.email = 'organizer-demo@example.com'
        public_user.save()
        public_organizer, _ = OrganizerProfile.objects.update_or_create(
            user=public_user,
            defaults={
                'phone': '509 3400 1111',
                'credit_balance': 10,
                'average_rating': 4.9,
                'total_ratings': 18,
            },
        )
        OrganizerSubscription.objects.update_or_create(
            organizer=public_organizer,
            plan=demo_plan,
            defaults={
                'end_date': now + timedelta(days=30),
                'payment_verified': True,
            },
        )

        digischool, _ = Sponsor.objects.update_or_create(
            name='DigiSchool Ayiti',
            defaults={'tier': 'principal', 'amount_paid': Decimal('5000'), 'is_active': True},
        )
        educa, _ = Sponsor.objects.update_or_create(
            name='EducaPlus',
            defaults={'tier': 'principal', 'amount_paid': Decimal('4500'), 'is_active': True},
        )
        foot_sponsor, _ = Sponsor.objects.update_or_create(
            name='Foot Passion',
            defaults={'tier': 'petit', 'amount_paid': Decimal('2500'), 'is_active': True},
        )
        bible_sponsor, _ = Sponsor.objects.update_or_create(
            name='Bible Life',
            defaults={'tier': 'petit', 'amount_paid': Decimal('2500'), 'is_active': True},
        )

        Tournament.objects.filter(
            slug__in=['konesans-battle-edition-1', 'konesans-battle-edition-2']
        ).update(status='cancelled')

        tournaments = [
            {
                'slug': 'konesans-battle-edisyon-3',
                'title': 'Konesans Battle — Edisyon 3',
                'description': 'Gwo tounwa konesans pou tout moun.',
                'category': battle,
                'entry_fee': Decimal('50'),
                'max_participants': 1000,
                'prizes': (Decimal('5000'), Decimal('3000'), Decimal('1500')),
                'status': 'open',
                'date_event': now + timedelta(hours=2, minutes=45),
                'sponsors': [digischool],
                'participants': 245,
            },
            {
                'slug': 'konesans-spesyal-kilti-jeneral',
                'title': 'Konesans Spesyal — Kilti Jeneral',
                'description': 'Tounwa kilti jeneral pou teste rapidite ak memwa.',
                'category': category,
                'entry_fee': Decimal('75'),
                'max_participants': 500,
                'prizes': (Decimal('7500'), Decimal('4000'), Decimal('2000')),
                'status': 'upcoming',
                'date_event': now + timedelta(days=1, hours=3),
                'sponsors': [educa],
                'participants': 0,
            },
            {
                'slug': 'konesans-foot-challenge',
                'title': 'Konesans Foot Challenge',
                'description': 'Pou moun ki konnen balon an tout bon.',
                'category': sport,
                'entry_fee': Decimal('50'),
                'max_participants': 800,
                'prizes': (Decimal('5000'), Decimal('3000'), Decimal('1500')),
                'status': 'in_progress',
                'date_event': now,
                'sponsors': [foot_sponsor],
                'participants': 312,
            },
            {
                'slug': 'bible-quiz-edisyon-2',
                'title': 'Bible Quiz — Edisyon 2',
                'description': 'Tounwa biblik pou kominote ak gwoup jèn.',
                'category': bible,
                'entry_fee': Decimal('50'),
                'max_participants': 600,
                'prizes': (Decimal('5000'), Decimal('3000'), Decimal('1500')),
                'status': 'completed',
                'date_event': now - timedelta(hours=6),
                'sponsors': [bible_sponsor],
                'participants': 600,
            },
        ]

        for item in tournaments:
            t, _ = Tournament.objects.update_or_create(
                slug=item['slug'],
                defaults={
                    'title': item['title'],
                    'description': item['description'],
                    'category': item['category'],
                    'entry_fee': item['entry_fee'],
                    'max_participants': item['max_participants'],
                    'prize_1st': item['prizes'][0],
                    'prize_2nd': item['prizes'][1],
                    'prize_3rd': item['prizes'][2],
                    'total_questions': 20,
                    'time_per_question': 30,
                    'date_open': now - timedelta(days=1),
                    'date_close': item['date_event'] - timedelta(minutes=30),
                    'date_event': item['date_event'],
                    'status': item['status'],
                },
            )
            t.sponsors.set(item['sponsors'])
            existing = t.registrations.filter(payment_verified=True).count()
            for i in range(existing, item['participants']):
                TournamentRegistration.objects.create(
                    tournament=t,
                    player_name=f'Jwè {i + 1}',
                    phone=f'5093{i % 10}{i % 10}{i % 10}{i % 10}000',
                    payment_method='moncash',
                    payment_reference=f'DEMO-{item["slug"]}-{i + 1}',
                    payment_verified=True,
                )

        match, _ = Match.objects.update_or_create(
            slug='demo-konesans-open-match',
            defaults={
                'organizer': organizer,
                'title': 'Demo Konesans Battle Live',
                'description': 'Yon match demo pou teste paj join_match la ak done reyèl.',
                'category': category,
                'max_participants': 100,
                'scheduled_at': now + timedelta(hours=3),
                'registration_end_date': now + timedelta(hours=2),
                'total_questions': 10,
                'time_per_question': 30,
                'theme': 'general',
                'rules': 'Reponn vit, pa pataje ekran, epi respekte lòt jwè yo.',
                'quiz_duration_minutes': 15,
                'results_delay_minutes': 10,
                'entry_fee': Decimal('50'),
                'first_prize_pct': Decimal('50'),
                'second_prize_pct': Decimal('30'),
                'third_prize_pct': Decimal('15'),
                'platform_fee_pct': Decimal('5'),
                'status': 'pending',
            },
        )

        participants = [
            ('Jean Demo', 'approved', 8, 10, 492),
            ('Ruth Demo', 'approved', 7, 10, 531),
            ('Carl Demo', 'pending', None, 0, None),
        ]
        for name, status, score, total_questions, time_taken_seconds in participants:
            MatchParticipant.objects.update_or_create(
                match=match,
                player_name=name,
                defaults={
                    'email': f'{name.lower().replace(" ", ".")}@example.com',
                    'phone': '509 3000 0000',
                    'status': status,
                    'score': score,
                    'total_questions': total_questions,
                    'time_taken_seconds': time_taken_seconds,
                },
            )

        logo_addon, _ = ContestAddon.objects.update_or_create(
            code='demo-logo',
            defaults={
                'name': 'Logo òganizatè',
                'description': 'Montre logo oswa non òganizatè a sou paj konkou a.',
                'price': Decimal('25'),
                'icon': '🏷️',
                'is_active': True,
            },
        )
        sponsor_addon, _ = ContestAddon.objects.update_or_create(
            code='demo-sponsor-page',
            defaults={
                'name': 'Page sponsor',
                'description': 'Ajoute yon espas sponsor pou patnè yo.',
                'price': Decimal('50'),
                'icon': '🤝',
                'is_active': True,
            },
        )

        room, _ = PrivateRoom.objects.update_or_create(
            room_id='DEMOARENA1',
            defaults={
                'creator_name': 'DigiSchool Ayiti',
                'name': 'Demo Room Konesans Arena',
                'description': 'Room demo pou teste paj room_payment la.',
                'plan_type': 'standard',
                'price': Decimal('100'),
                'category': category,
                'max_members': 50,
                'total_questions': 20,
                'duration_hours': 72,
                'access_code': 'ARENA',
                'show_organizer_name': True,
                'show_logo': True,
                'show_banner': True,
                'has_sponsor_page': True,
                'allow_export': True,
                'is_featured': True,
                'participant_fee': Decimal('25'),
                'commission_rate': Decimal('10'),
                'is_active': True,
                'expires_at': now + timedelta(days=3),
            },
        )
        for addon in [logo_addon, sponsor_addon]:
            ContestAddonSelection.objects.update_or_create(
                room=room,
                addon=addon,
                defaults={'price_at_purchase': addon.price},
            )

        room_scores = [
            ('Mika Demo', 18, 20),
            ('Sara Demo', 17, 20),
            ('Nico Demo', 15, 20),
        ]
        for player_name, score, total_questions in room_scores:
            PrivateRoomScore.objects.update_or_create(
                room=room,
                player_name=player_name,
                defaults={'score': score, 'total_questions': total_questions},
            )

        self.stdout.write(self.style.SUCCESS('Demo data ready.'))
        self.stdout.write(f'  Join match: /jwen/{match.slug}/')
        self.stdout.write(f'  Room payment: /room/{room.room_id}/paiement/')
