from django.core.management.base import BaseCommand
from django.utils import timezone
from datetime import timedelta
from quiz.models import Match


class Command(BaseCommand):
    help = 'Make matches expire 48h after scheduled_at'

    def handle(self, *args, **options):
        cutoff = timezone.now() - timedelta(hours=48)
        expired = Match.objects.filter(
            status__in=['pending', 'ready'],
            scheduled_at__lt=cutoff,
        )
        count = expired.count()
        expired.update(status='expired')
        self.stdout.write(self.style.SUCCESS(f'{count} match ekspire.'))
