from django.core.management.base import BaseCommand
from django.utils import timezone
from quiz.models import Match, MatchReminder


class Command(BaseCommand):
    help = 'Create reminders for matches starting soon (30/20/10/5 min)'

    def handle(self, *args, **options):
        now = timezone.now()
        reminders = []
        for match in Match.objects.filter(status__in=['pending', 'ready'], scheduled_at__gt=now):
            diff = (match.scheduled_at - now).total_seconds()
            types = [(1800, '30min'), (1200, '20min'), (600, '10min'), (300, '5min')]
            for sec, rtype in types:
                if diff <= sec and not MatchReminder.objects.filter(match=match, reminder_type=rtype).exists():
                    MatchReminder.objects.create(match=match, reminder_type=rtype)
                    reminders.append(f'{match.title} — {rtype}')

        if reminders:
            for r in reminders:
                self.stdout.write(f'  🔔 {r}')
            self.stdout.write(self.style.SUCCESS(f'{len(reminders)} raple kreye.'))
        else:
            self.stdout.write('Pa gen raple pou kounye a.')
