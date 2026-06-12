from django.core.management.base import BaseCommand
from quiz.models import SubscriptionPlan

STARTER = {
    'max_matches_per_month': 3,
    'max_participants_per_match': 100,
    'max_questions_per_match': 20,
    'timer_customizable': False,
    'import_excel': False,
    'collect_email_phone': False,
    'public_ranking': True,
    'export_results': False,
    'organizer_logo': False,
    'question_bank': False,
    'random_questions': False,
    'anti_cheat': False,
    'sponsor_page': False,
    'winner_certificate': False,
    'pdf_report': False,
    'stats_dashboard': False,
    'priority_support': False,
    'full_branding': False,
}

STANDARD = {
    'max_matches_per_month': 10,
    'max_participants_per_match': 1000,
    'max_questions_per_match': 50,
    'timer_customizable': True,
    'import_excel': True,
    'collect_email_phone': True,
    'public_ranking': True,
    'export_results': True,
    'organizer_logo': True,
    'question_bank': False,
    'random_questions': False,
    'anti_cheat': False,
    'sponsor_page': False,
    'winner_certificate': False,
    'pdf_report': False,
    'stats_dashboard': False,
    'priority_support': False,
    'full_branding': False,
}

PRO = {
    'max_matches_per_month': 0,
    'max_participants_per_match': 5000,
    'max_questions_per_match': 0,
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
    'full_branding': False,
}

PLANS = [
    {'name': 'Starter', 'price_per_month': 50, 'description': 'Pou komanse — klas, gwoup WhatsApp', **STARTER},
    {'name': 'Standard', 'price_per_month': 100, 'description': 'Pou lekòl, paj Facebook, òganizasyon', **STANDARD},
    {'name': 'Pro', 'price_per_month': 150, 'description': 'Pou gwo konkou, sponsors, 1000+ participants', **PRO},
    {'name': 'Event Spesyal', 'price_per_month': 0, 'description': 'Gwo tournoi, live final — pri négocié', 'is_active': False, **PRO},
]


class Command(BaseCommand):
    help = 'Seede plan abònman yo (Starter / Standard / Pro / Event)'

    def handle(self, *args, **options):
        for p in PLANS:
            name = p.pop('name')
            obj, created = SubscriptionPlan.objects.update_or_create(
                name=name,
                defaults=p
            )
            if created:
                self.stdout.write(self.style.SUCCESS(f'  ✅ Kreye: {obj.name} — {obj.price_per_month} G/mwa'))
            else:
                self.stdout.write(f'  🔄 Mete ajou: {obj.name} — {obj.price_per_month} G/mwa')
