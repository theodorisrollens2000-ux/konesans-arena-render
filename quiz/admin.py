from django.contrib import admin
from .models import (
    Category, Question, QuizSession, Answer, Challenge,
    Sponsor, Tournament, TournamentRegistration, PrivateRoom,
    PrivateRoomScore, Payment, LocalAd, PlayerProfile,
    ContestAddon, ContestAddonSelection,
    OrganizerProfile, SubscriptionPlan, OrganizerSubscription, PlanService,
    MatchCreditPack, CreditPurchase,
    Match, MatchAnswerLog, MatchParticipant, MatchSecurityEvent, OrganizerRating, MatchReminder,
    PlatformRevenue, Banner, AdClick, AdImpression, AdPlacement, AIGenerationLog,
    AuditLog, DeviceFingerprint, Dispute, FraudFlag, IPLog, LeaderboardSnapshot,
    LedgerEntry, Notification, MatchSession, OrganizerPayout, PaymentTransaction,
    PlatformFee, PrizeDistribution, PrizePool, RateLimitLog, Refund, SponsorCampaign,
    Wallet, WithdrawalRequest
)


class QuestionAdmin(admin.ModelAdmin):
    list_display = ['text', 'category', 'difficulty', 'points', 'correct_answer', 'created_at']
    list_filter = ['category', 'difficulty']
    search_fields = ['text']


class QuizSessionAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'category', 'score', 'total_questions', 'completed', 'current_question_index', 'created_at']
    list_filter = ['completed', 'category']
    search_fields = ['player_name', 'session_id']


class ChallengeAdmin(admin.ModelAdmin):
    list_display = ['challenge_code', 'challenger_name', 'challenged_name', 'completed', 'created_at']


class TournamentAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'entry_fee', 'participant_count', 'date_event', 'profit']
    list_filter = ['status', 'category']
    prepopulated_fields = {'slug': ('title',)}
    filter_horizontal = ['sponsors']


class TournamentRegistrationAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'tournament', 'payment_verified', 'score', 'position', 'prize_won']
    list_filter = ['payment_verified', 'tournament']
    search_fields = ['player_name', 'phone']


class PrivateRoomAdmin(admin.ModelAdmin):
    list_display = ['name', 'creator_name', 'plan_type', 'price', 'max_members', 'is_active', 'is_expired']
    list_filter = ['plan_type', 'is_active', 'is_featured']
    search_fields = ['name', 'creator_name']


class ContestAddonAdmin(admin.ModelAdmin):
    list_display = ['name', 'code', 'price', 'is_active']
    list_filter = ['is_active']


class ContestAddonSelectionAdmin(admin.ModelAdmin):
    list_display = ['room', 'addon', 'price_at_purchase', 'created_at']


class PaymentAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'amount', 'method', 'status', 'gateway_order_id', 'tournament', 'created_at']
    list_filter = ['status', 'method']
    search_fields = ['player_name', 'reference', 'gateway_order_id', 'gateway_transaction_id', 'phone']
    readonly_fields = ['checkout_url', 'gateway_payload', 'verified_at']


class SponsorAdmin(admin.ModelAdmin):
    list_display = ['name', 'tier', 'amount_paid', 'is_active']
    list_filter = ['tier', 'is_active']


class LocalAdAdmin(admin.ModelAdmin):
    list_display = ['title', 'advertiser', 'is_active', 'impressions', 'clicks']
    list_filter = ['is_active']


class PlayerProfileAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'games_played', 'best_score', 'tournaments_won', 'total_earnings']
    search_fields = ['player_name']


admin.site.register(Category)
admin.site.register(Question, QuestionAdmin)
admin.site.register(QuizSession, QuizSessionAdmin)
admin.site.register(Answer)
admin.site.register(Challenge, ChallengeAdmin)
admin.site.register(Sponsor, SponsorAdmin)
admin.site.register(Tournament, TournamentAdmin)
admin.site.register(TournamentRegistration, TournamentRegistrationAdmin)
admin.site.register(PrivateRoom, PrivateRoomAdmin)
admin.site.register(PrivateRoomScore)
admin.site.register(Payment, PaymentAdmin)
admin.site.register(LocalAd, LocalAdAdmin)
admin.site.register(PlayerProfile, PlayerProfileAdmin)
admin.site.register(ContestAddon, ContestAddonAdmin)
admin.site.register(ContestAddonSelection, ContestAddonSelectionAdmin)


class OrganizerProfileAdmin(admin.ModelAdmin):
    list_display = ['user', 'credit_balance', 'total_matches_created', 'average_rating', 'total_ratings']
    search_fields = ['user__username']


class MatchCreditPackAdmin(admin.ModelAdmin):
    list_display = ['name', 'matches_count', 'price', 'is_active']
    list_filter = ['is_active']


class CreditPurchaseAdmin(admin.ModelAdmin):
    list_display = ['organizer', 'pack', 'matches_added', 'amount_paid', 'method', 'payment_verified', 'created_at']
    list_filter = ['payment_verified', 'method']
    search_fields = ['organizer__user__username', 'reference']
    actions = ['verify_payment']

    def save_model(self, request, obj, form, change):
        was_verified = CreditPurchase.objects.filter(pk=obj.pk).values_list('payment_verified', flat=True).first()
        super().save_model(request, obj, form, change)
        if obj.payment_verified and not was_verified:
            profile = obj.organizer
            profile.credit_balance += obj.matches_added
            profile.save()

    def verify_payment(self, request, queryset):
        for purchase in queryset.filter(payment_verified=False):
            purchase.payment_verified = True
            purchase.save()
            profile = purchase.organizer
            profile.credit_balance += purchase.matches_added
            profile.save()
        self.message_user(request, f"{queryset.count()} acha verifye — kredi ajoute.")
    verify_payment.short_description = "Verifye paieman yo epi ajoute kredi"


class MatchAdmin(admin.ModelAdmin):
    list_display = ['title', 'organizer', 'status', 'max_participants', 'approved_count', 'scheduled_at', 'entry_fee', 'is_expired']
    list_filter = ['status', 'category']
    search_fields = ['title', 'organizer__user__username']
    fieldsets = [
        (None, {'fields': ['organizer', 'title', 'slug', 'description', 'theme', 'rules', 'category', 'status']}),
        ('Konfigirasyon jwe', {'fields': ['max_participants', 'scheduled_at', 'registration_end_date', 'total_questions', 'quiz_duration_minutes', 'time_per_question', 'access_code']}),
        ('Lajan & Prim', {'fields': ['entry_fee', 'first_prize_pct', 'second_prize_pct', 'third_prize_pct', 'platform_fee_pct', 'organizer_share_pct']}),
        ('Tan', {'fields': ['created_at', 'updated_at', 'launched_at', 'completed_at']}),
    ]
    readonly_fields = ['slug', 'created_at', 'updated_at', 'launched_at', 'completed_at']


class MatchParticipantAdmin(admin.ModelAdmin):
    list_display = ['player_name', 'email', 'phone', 'match', 'status', 'score', 'position', 'attempt_locked', 'token']
    list_filter = ['status', 'attempt_locked']
    search_fields = ['player_name', 'email', 'phone']


class MatchAnswerLogAdmin(admin.ModelAdmin):
    list_display = ['participant', 'question', 'selected_answer', 'is_correct', 'points_awarded', 'answered_in_seconds', 'created_at']
    list_filter = ['is_correct', 'created_at']
    search_fields = ['participant__player_name', 'question__text']
    readonly_fields = ['created_at']


class MatchSecurityEventAdmin(admin.ModelAdmin):
    list_display = ['participant', 'event_type', 'ip_address', 'created_at']
    list_filter = ['event_type', 'created_at']
    search_fields = ['participant__player_name', 'event_type', 'ip_address']
    readonly_fields = ['created_at']


class OrganizerRatingAdmin(admin.ModelAdmin):
    list_display = ['organizer', 'participant_name', 'rating', 'match', 'created_at']
    list_filter = ['rating']


class SubscriptionPlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'price_per_month', 'max_matches_per_month', 'max_participants_per_match', 'is_active']


class OrganizerSubscriptionAdmin(admin.ModelAdmin):
    list_display = ['organizer', 'plan', 'start_date', 'end_date', 'payment_verified', 'is_active']
    list_filter = ['payment_verified', 'plan']


class PlanServiceAdmin(admin.ModelAdmin):
    list_display = ['name', 'price_min', 'price_max', 'is_active', 'order']
    list_editable = ['order', 'is_active']


admin.site.register(OrganizerProfile, OrganizerProfileAdmin)
admin.site.register(SubscriptionPlan, SubscriptionPlanAdmin)
admin.site.register(OrganizerSubscription, OrganizerSubscriptionAdmin)
admin.site.register(PlanService, PlanServiceAdmin)
admin.site.register(MatchCreditPack, MatchCreditPackAdmin)
admin.site.register(CreditPurchase, CreditPurchaseAdmin)
admin.site.register(Match, MatchAdmin)
admin.site.register(MatchParticipant, MatchParticipantAdmin)
admin.site.register(MatchAnswerLog, MatchAnswerLogAdmin)
admin.site.register(MatchSecurityEvent, MatchSecurityEventAdmin)
admin.site.register(OrganizerRating, OrganizerRatingAdmin)


class MatchReminderAdmin(admin.ModelAdmin):
    list_display = ['match', 'reminder_type', 'sent_at']
    list_filter = ['reminder_type']


admin.site.register(MatchReminder, MatchReminderAdmin)


class PlatformRevenueAdmin(admin.ModelAdmin):
    list_display = ['match', 'total_collected', 'platform_fee_amount', 'organizer_net', 'created_at']
    readonly_fields = list_display


admin.site.register(PlatformRevenue, PlatformRevenueAdmin)


@admin.register(Banner)
class BannerAdmin(admin.ModelAdmin):
    list_display = ['title', 'position', 'is_active', 'sort_order']
    list_editable = ['is_active', 'sort_order']


class LedgerEntryAdmin(admin.ModelAdmin):
    list_display = ['entry_type', 'amount', 'currency', 'status', 'match', 'tournament', 'participant', 'created_at']
    list_filter = ['entry_type', 'status', 'currency']
    search_fields = ['reference', 'idempotency_key', 'participant__player_name', 'match__title', 'tournament__title']
    readonly_fields = ['created_at']


class PaymentTransactionAdmin(admin.ModelAdmin):
    list_display = ['transaction_type', 'provider', 'status', 'amount', 'match', 'tournament', 'created_at']
    list_filter = ['transaction_type', 'provider', 'status']
    search_fields = ['provider_reference', 'provider_order_id', 'idempotency_key']
    readonly_fields = ['created_at', 'updated_at', 'verified_at']


class PrizePoolAdmin(admin.ModelAdmin):
    list_display = ['match', 'tournament', 'total_collected', 'platform_fee', 'prize_pool_amount', 'status', 'locked_at']
    list_filter = ['status', 'currency']


class PrizeDistributionAdmin(admin.ModelAdmin):
    list_display = ['prize_pool', 'rank', 'winner_name', 'amount', 'status', 'created_at']
    list_filter = ['status', 'rank']
    search_fields = ['winner_name']


class FraudFlagAdmin(admin.ModelAdmin):
    list_display = ['participant', 'match', 'flag_type', 'severity', 'status', 'risk_score', 'created_at']
    list_filter = ['severity', 'status', 'flag_type']
    search_fields = ['participant__player_name', 'flag_type']


class NotificationAdmin(admin.ModelAdmin):
    list_display = ['title', 'user', 'player_profile', 'organizer', 'channel', 'status', 'created_at']
    list_filter = ['channel', 'status']
    search_fields = ['title', 'message']


class AdPlacementAdmin(admin.ModelAdmin):
    list_display = ['position', 'ad', 'banner', 'campaign', 'is_active', 'weight', 'created_at']
    list_filter = ['position', 'is_active']


class AdImpressionAdmin(admin.ModelAdmin):
    list_display = ['placement', 'match', 'tournament', 'ip_address', 'created_at']
    list_filter = ['created_at']


class AdClickAdmin(admin.ModelAdmin):
    list_display = ['placement', 'match', 'tournament', 'ip_address', 'created_at']
    list_filter = ['created_at']


admin.site.register(Wallet)
admin.site.register(PaymentTransaction, PaymentTransactionAdmin)
admin.site.register(LedgerEntry, LedgerEntryAdmin)
admin.site.register(PrizePool, PrizePoolAdmin)
admin.site.register(PrizeDistribution, PrizeDistributionAdmin)
admin.site.register(PlatformFee)
admin.site.register(OrganizerPayout)
admin.site.register(WithdrawalRequest)
admin.site.register(Refund)
admin.site.register(Dispute)
admin.site.register(AuditLog)
admin.site.register(Notification, NotificationAdmin)
admin.site.register(MatchSession)
admin.site.register(FraudFlag, FraudFlagAdmin)
admin.site.register(LeaderboardSnapshot)
admin.site.register(SponsorCampaign)
admin.site.register(AdPlacement, AdPlacementAdmin)
admin.site.register(AdImpression, AdImpressionAdmin)
admin.site.register(AdClick, AdClickAdmin)
admin.site.register(AIGenerationLog)
admin.site.register(DeviceFingerprint)
admin.site.register(IPLog)
admin.site.register(RateLimitLog)
