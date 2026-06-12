from django.core.management.base import BaseCommand
from quiz.models import PlanService

SERVICES = [
    {'name': 'Configuration quiz', 'price_min': 500, 'price_max': 2000, 'order': 1, 'description': 'Nou konfigire quiz la pou ou'},
    {'name': 'Ajout questions', 'price_min': 250, 'price_max': 1000, 'order': 2, 'description': 'Nou ajoute kesyon pou ou'},
    {'name': 'Création affiche promo', 'price_min': 500, 'price_max': 1500, 'order': 3, 'description': 'Nou kreye yon afich pou fè promosyon'},
    {'name': 'Page sponsor personnalisée', 'price_min': 1000, 'price_max': 1000, 'order': 4, 'description': 'Yon paj espesyal pou sponsor ou'},
    {'name': 'Rapport PDF final', 'price_min': 500, 'price_max': 500, 'order': 5, 'description': 'Rapò PDF sou rezilta konkou a'},
    {'name': 'Certificats gagnants', 'price_min': 500, 'price_max': 1500, 'order': 6, 'description': 'Sètifika pou ganyan yo'},
    {'name': 'Support live pandan konkou', 'price_min': 1500, 'price_max': 5000, 'order': 7, 'description': 'Ekip la ak ou an dirèk pandan konkou a'},
]


class Command(BaseCommand):
    help = 'Seede sèvis opsyonèl yo'

    def handle(self, *args, **options):
        for s in SERVICES:
            obj, created = PlanService.objects.update_or_create(
                name=s['name'], defaults=s
            )
            self.stdout.write(f'  {"✅" if created else "🔄"} {obj.name}')
