from django.utils import timezone
from .models import Banner, MatchParticipant, Sponsor


def banners(request):
    return {
        'top_banners': Banner.objects.filter(is_active=True, position='top')[:5],
        'sidebar_banners': Banner.objects.filter(is_active=True, position='sidebar')[:3],
        'bottom_banners': Banner.objects.filter(is_active=True, position='bottom')[:5],
        'inline_banners': Banner.objects.filter(is_active=True, position='inline')[:3],
    }


def monthly_champion(request):
    now = timezone.now()
    month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
    champion = MatchParticipant.objects.filter(
        played_at__gte=month_start,
        score__isnull=False,
        match__status='completed',
    ).order_by('-score', 'time_taken_seconds').first()
    sponsors = Sponsor.objects.filter(is_active=True)[:3]
    return {
        'monthly_champion': champion,
        'monthly_sponsors': sponsors,
    }