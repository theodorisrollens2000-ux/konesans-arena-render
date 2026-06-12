from decimal import Decimal

from django.db import transaction
from django.utils import timezone

from quiz.models import (
    LedgerEntry,
    LeaderboardSnapshot,
    Match,
    MatchParticipant,
    Notification,
    OrganizerPayout,
    PlatformFee,
    PlayerProfile,
    PrizeDistribution,
    PrizePool,
)


def money_amount(value):
    return Decimal(value or 0).quantize(Decimal('0.01'))


def player_profile_for_name(player_name):
    profile, _ = PlayerProfile.objects.get_or_create(player_name=player_name)
    return profile


def ensure_ledger_entry(idempotency_key, **defaults):
    entry, _ = LedgerEntry.objects.update_or_create(
        idempotency_key=idempotency_key,
        defaults={
            **defaults,
            'reference': defaults.get('reference') or idempotency_key,
        },
    )
    return entry


def prize_percent_for_position(match, position):
    if position == 1:
        return match.first_prize_pct
    if position == 2:
        return match.second_prize_pct
    if position == 3:
        return match.third_prize_pct
    return Decimal('0')


def snapshot_rows(ranked):
    return [
        {
            'rank': index + 1,
            'player_name': participant.player_name,
            'score': participant.score,
            'time_taken_seconds': participant.time_taken_seconds,
            'prize_won': str(money_amount(participant.prize_won or 0)),
        }
        for index, participant in enumerate(ranked)
    ]


def ensure_winner_notification(participant):
    if not participant.prize_won or participant.prize_won <= 0:
        return None
    profile = player_profile_for_name(participant.player_name)
    title = 'Prim ou disponib'
    message = (
        f'Ou fini #{participant.position} nan {participant.match.title} '
        f'epi ou genyen {money_amount(participant.prize_won)} HTG.'
    )
    notification = Notification.objects.filter(
        player_profile=profile,
        title=title,
        message=message,
        channel='in_app',
    ).first()
    if notification:
        return notification
    return Notification.objects.create(
        player_profile=profile,
        title=title,
        message=message,
        channel='in_app',
        status='pending',
        metadata={
            'match_id': participant.match_id,
            'participant_id': participant.id,
            'rank': participant.position,
            'prize_won': str(money_amount(participant.prize_won)),
        },
    )


def ensure_match_financial_records(match):
    with transaction.atomic():
        match = Match.objects.select_for_update().get(pk=match.pk)
        ranked = list(
            MatchParticipant.objects.select_for_update()
            .filter(match=match, status='approved', score__isnull=False)
            .order_by('-score', 'time_taken_seconds', 'played_at', 'registered_at', 'id')
        )
        total_collected = money_amount(match.total_prize_pool)
        platform_fee_amount = money_amount(match.platform_fee)
        organizer_revenue = money_amount(match.organizer_share)
        prize_pool_amount = money_amount(max(total_collected - platform_fee_amount - organizer_revenue, Decimal('0')))

        pool, _ = PrizePool.objects.update_or_create(
            match=match,
            defaults={
                'total_collected': total_collected,
                'platform_fee': platform_fee_amount,
                'prize_pool_amount': prize_pool_amount,
                'organizer_revenue': organizer_revenue,
                'currency': 'HTG',
                'status': 'distributed' if match.status == 'completed' else 'locked',
                'locked_at': match.completed_at or timezone.now(),
            },
        )

        for participant in MatchParticipant.objects.filter(match=match, status='approved'):
            player_profile = player_profile_for_name(participant.player_name)
            ensure_ledger_entry(
                f'match:{match.id}:entry_fee:{participant.id}',
                entry_type='ENTRY_FEE',
                amount=money_amount(match.entry_fee),
                currency='HTG',
                player_profile=player_profile,
                organizer=match.organizer,
                match=match,
                participant=participant,
                metadata={'player_name': participant.player_name},
            )

        platform_entry = ensure_ledger_entry(
            f'match:{match.id}:platform_fee',
            entry_type='PLATFORM_FEE',
            amount=platform_fee_amount,
            currency='HTG',
            organizer=match.organizer,
            match=match,
            metadata={'platform_fee_pct': str(match.platform_fee_pct)},
        )
        PlatformFee.objects.update_or_create(
            match=match,
            defaults={
                'ledger_entry': platform_entry,
                'amount': platform_fee_amount,
                'percent': match.platform_fee_pct,
                'currency': 'HTG',
            },
        )

        ensure_ledger_entry(
            f'match:{match.id}:prize_pool',
            entry_type='PRIZE_POOL',
            amount=prize_pool_amount,
            currency='HTG',
            organizer=match.organizer,
            match=match,
            metadata={'total_collected': str(total_collected)},
        )

        if organizer_revenue > 0:
            organizer_entry = ensure_ledger_entry(
                f'match:{match.id}:organizer_revenue',
                entry_type='ORGANIZER_REVENUE',
                amount=organizer_revenue,
                currency='HTG',
                organizer=match.organizer,
                match=match,
                metadata={'organizer_share_pct': str(match.organizer_share_pct)},
            )
            OrganizerPayout.objects.update_or_create(
                organizer=match.organizer,
                match=match,
                defaults={
                    'ledger_entry': organizer_entry,
                    'amount': organizer_revenue,
                    'currency': 'HTG',
                    'status': 'approved',
                },
            )

        for participant in ranked:
            prize = money_amount(participant.prize_won or 0)
            if prize <= 0:
                continue
            player_profile = player_profile_for_name(participant.player_name)
            distribution_entry = ensure_ledger_entry(
                f'match:{match.id}:prize_distribution:{participant.id}',
                entry_type='PRIZE_DISTRIBUTION',
                amount=prize,
                currency='HTG',
                player_profile=player_profile,
                organizer=match.organizer,
                match=match,
                participant=participant,
                metadata={
                    'rank': participant.position,
                    'player_name': participant.player_name,
                },
            )
            PrizeDistribution.objects.update_or_create(
                prize_pool=pool,
                rank=participant.position,
                defaults={
                    'participant': participant,
                    'winner_name': participant.player_name,
                    'percent': prize_percent_for_position(match, participant.position),
                    'amount': prize,
                    'status': 'approved',
                    'ledger_entry': distribution_entry,
                },
            )
            ensure_winner_notification(participant)

        if not LeaderboardSnapshot.objects.filter(match=match, is_final=True).exists():
            LeaderboardSnapshot.objects.create(
                match=match,
                data=snapshot_rows(ranked),
                is_final=True,
            )

    return pool
