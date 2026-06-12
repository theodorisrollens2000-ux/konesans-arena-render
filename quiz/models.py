from django.db import models
import uuid
import random
import string
from django.utils import timezone
from django.utils.text import slugify
from django.contrib.auth.models import User
from datetime import timedelta
from decimal import Decimal


class Category(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    icon = models.CharField(max_length=10, default='📚')

    class Meta:
        verbose_name_plural = 'Categories'

    def __str__(self):
        return self.name


class Question(models.Model):
    DIFFICULTY_CHOICES = [
        ('fasil', 'Fasil'),
        ('mwayen', 'Mwayen'),
        ('difisil', 'Difisil'),
    ]
    category = models.ForeignKey(Category, on_delete=models.CASCADE, related_name='questions')
    text = models.CharField(max_length=500)
    option_a = models.CharField(max_length=300)
    option_b = models.CharField(max_length=300)
    option_c = models.CharField(max_length=300)
    option_d = models.CharField(max_length=300)
    correct_answer = models.CharField(max_length=1, choices=[('a', 'A'), ('b', 'B'), ('c', 'C'), ('d', 'D')])
    difficulty = models.CharField(max_length=10, choices=DIFFICULTY_CHOICES, default='mwayen')
    points = models.PositiveIntegerField(default=30, help_text='Pwen maksimòm kesyon an (egzanp 20, 30, 50, 100)')
    explanation = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.text[:60]


class QuizSession(models.Model):
    player_name = models.CharField(max_length=100)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField(default=10)
    completed = models.BooleanField(default=False)
    question_ids = models.TextField(blank=True)
    current_question_index = models.IntegerField(default=0)
    current_question_started_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, unique=True, default='')

    def save(self, *args, **kwargs):
        if not self.session_id:
            self.session_id = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.player_name} - {self.score}/{self.total_questions}"


class Answer(models.Model):
    session = models.ForeignKey(QuizSession, on_delete=models.CASCADE, related_name='answers')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.CharField(max_length=1)
    is_correct = models.BooleanField(default=False)

    def __str__(self):
        return f"{self.session.player_name} - Q{self.question.id}: {'✓' if self.is_correct else '✗'}"


class Challenge(models.Model):
    challenger_name = models.CharField(max_length=100)
    challenge_code = models.CharField(max_length=20, unique=True, default='')
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    challenger_score = models.IntegerField(default=0)
    challenged_name = models.CharField(max_length=100, blank=True)
    challenged_score = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    completed = models.BooleanField(default=False)

    def save(self, *args, **kwargs):
        if not self.challenge_code:
            self.challenge_code = ''.join(random.choices(string.ascii_uppercase + string.digits, k=8))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"Challenge {self.challenge_code} by {self.challenger_name}"


class Sponsor(models.Model):
    TIER_CHOICES = [
        ('petit', 'Petit — 2 500 G'),
        ('principal', 'Prensipal — 5 000 G'),
        ('mensuel', 'Mansyèl — 15 000 G'),
    ]
    name = models.CharField(max_length=200)
    logo = models.ImageField(upload_to='sponsors/', blank=True, null=True)
    website = models.URLField(blank=True)
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='petit')
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-amount_paid']

    def __str__(self):
        return f"{self.name} ({self.get_tier_display()})"


class Tournament(models.Model):
    STATUS_CHOICES = [
        ('upcoming', 'Ap vini'),
        ('open', 'Enskripsyon ouvè'),
        ('closed', 'Enskripsyon femen'),
        ('in_progress', 'Ap dewoule'),
        ('completed', 'Fini'),
        ('cancelled', 'Anile'),
    ]
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField()
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    entry_fee = models.DecimalField(max_digits=10, decimal_places=2, help_text='An goud (G)')
    max_participants = models.IntegerField(default=100)
    prize_1st = models.DecimalField(max_digits=10, decimal_places=2, help_text='1ye pri an G')
    prize_2nd = models.DecimalField(max_digits=10, decimal_places=2, help_text='2yèm pri an G')
    prize_3rd = models.DecimalField(max_digits=10, decimal_places=2, help_text='3yèm pri an G')
    total_questions = models.IntegerField(default=20)
    time_per_question = models.IntegerField(default=30, help_text='Segonn')
    date_open = models.DateTimeField(help_text='Kòmansman enskripsyon')
    date_close = models.DateTimeField(help_text='Fen enskripsyon')
    date_event = models.DateTimeField(help_text='Dat Tounwa a')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='upcoming')
    sponsors = models.ManyToManyField(Sponsor, blank=True, related_name='tournaments')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-date_event']

    @property
    def total_collected(self):
        return self.registrations.filter(payment_verified=True).count() * float(self.entry_fee)

    @property
    def total_prizes(self):
        return float(self.prize_1st + self.prize_2nd + self.prize_3rd)

    @property
    def profit(self):
        return self.total_collected - self.total_prizes

    @property
    def participant_count(self):
        return self.registrations.filter(payment_verified=True).count()

    def __str__(self):
        return self.title


class TournamentRegistration(models.Model):
    PAYMENT_METHOD_CHOICES = [
        ('moncash', 'MonCash'),
        ('natcash', 'NatCash'),
        ('cash', 'Lajan Kontan'),
    ]
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, related_name='registrations')
    player_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20, blank=True, help_text='Nimewo telefon pou MonCash/NatCash')
    email = models.EmailField(blank=True)
    payment_method = models.CharField(max_length=20, choices=PAYMENT_METHOD_CHOICES, default='moncash')
    payment_reference = models.CharField(max_length=200, blank=True, help_text='ID transaksyon MonCash/NatCash')
    payment_verified = models.BooleanField(default=False)
    score = models.IntegerField(null=True, blank=True)
    total_questions = models.IntegerField(default=20)
    position = models.IntegerField(null=True, blank=True)
    prize_won = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    session_id = models.CharField(max_length=100, unique=True, default='')

    class Meta:
        ordering = ['-score', 'registered_at']

    def save(self, *args, **kwargs):
        if not self.session_id:
            self.session_id = ''.join(random.choices(string.ascii_lowercase + string.digits, k=16))
        super().save(*args, **kwargs)

    def __str__(self):
        return f"{self.player_name} - {self.tournament.title}"


class PrivateRoom(models.Model):
    PLAN_CHOICES = [
        ('ti_konkou', 'Ti Konkou — 50 G'),
        ('standard', 'Standard — 100 G'),
        ('pro', 'Pro — 150 G'),
    ]
    creator_name = models.CharField(max_length=100)
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    plan_type = models.CharField(max_length=20, choices=PLAN_CHOICES, default='ti_konkou')
    price = models.DecimalField(max_digits=10, decimal_places=2, default=50)
    logo = models.ImageField(upload_to='rooms/', blank=True, null=True)
    banner = models.ImageField(upload_to='rooms/banners/', blank=True, null=True)
    max_members = models.IntegerField(default=20)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    total_questions = models.IntegerField(default=10)
    duration_hours = models.IntegerField(default=24, help_text='Dire konkou a an èdtan')
    expires_at = models.DateTimeField(null=True, blank=True, help_text='Dat ekspirasyon konkou a')
    access_code = models.CharField(max_length=20, blank=True, help_text='Kòd aksè si ou vle')
    show_organizer_name = models.BooleanField(default=True, help_text='Montre non òganizatè a')
    show_logo = models.BooleanField(default=False, help_text='Montre logo òganizatè a')
    show_banner = models.BooleanField(default=False, help_text='Montre banner')
    has_certificate = models.BooleanField(default=False, help_text='Sètifika pou ganyan')
    has_sponsor_page = models.BooleanField(default=False, help_text='Page sponsor')
    allow_export = models.BooleanField(default=False, help_text='Ekspòte lis patisipan yo')
    is_featured = models.BooleanField(default=False, help_text='Montre sou paj prensipal')
    participant_fee = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True, help_text='Kantite lajan patisipan yo peye (si konkou a se pou lajan)')
    commission_rate = models.DecimalField(max_digits=5, decimal_places=2, default=10.00, help_text='Pousantaj komisyon sou frais patisipasyon (nan %)')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    room_id = models.CharField(max_length=50, unique=True, default='')

    class Meta:
        ordering = ['-created_at']

    def save(self, *args, **kwargs):
        if not self.room_id:
            self.room_id = ''.join(random.choices(string.ascii_uppercase + string.digits, k=10))
        if not self.slug:
            base = self.name.lower().replace(' ', '-')[:50]
            self.slug = f"{base}-{self.room_id[:6].lower()}"
        if not self.expires_at and self.duration_hours:
            self.expires_at = timezone.now() + timedelta(hours=self.duration_hours)
        super().save(*args, **kwargs)

    @property
    def is_expired(self):
        if self.expires_at:
            return timezone.now() > self.expires_at
        return False

    @property
    def total_collected_from_participants(self):
        if not self.participant_fee:
            return 0
        return self.scores.count() * float(self.participant_fee)

    @property
    def platform_commission(self):
        return self.total_collected_from_participants * float(self.commission_rate) / 100

    @property
    def addons_total(self):
        return sum((s.price_at_purchase for s in self.addon_selections.all()), Decimal('0'))

    @property
    def total_paid(self):
        return self.price + self.addons_total

    def __str__(self):
        return f"{self.name} ({self.get_plan_type_display()})"


class ContestAddon(models.Model):
    code = models.CharField(max_length=50, unique=True)
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price = models.DecimalField(max_digits=10, decimal_places=2)
    icon = models.CharField(max_length=10, default='➕')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['price']

    def __str__(self):
        return f"{self.icon} {self.name} — {self.price} G"


class ContestAddonSelection(models.Model):
    room = models.ForeignKey(PrivateRoom, on_delete=models.CASCADE, related_name='addon_selections')
    addon = models.ForeignKey(ContestAddon, on_delete=models.CASCADE)
    price_at_purchase = models.DecimalField(max_digits=10, decimal_places=2)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['room', 'addon']

    def __str__(self):
        return f"{self.room.name} + {self.addon.name}"


class PrivateRoomScore(models.Model):
    room = models.ForeignKey(PrivateRoom, on_delete=models.CASCADE, related_name='scores')
    player_name = models.CharField(max_length=100)
    score = models.IntegerField(default=0)
    total_questions = models.IntegerField(default=10)
    played_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-score']

    def __str__(self):
        return f"{self.player_name} - {self.score}/{self.total_questions} - {self.room.name}"


class Payment(models.Model):
    PAYMENT_METHODS = [
        ('moncash', 'MonCash'),
        ('natcash', 'NatCash'),
        ('cash', 'Lajan Kontan'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('verified', 'Verifye'),
        ('rejected', 'Refize'),
    ]
    player_name = models.CharField(max_length=100)
    phone = models.CharField(max_length=20)
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PAYMENT_METHODS)
    reference = models.CharField(max_length=200, blank=True)
    gateway_order_id = models.CharField(max_length=120, blank=True, db_index=True)
    gateway_transaction_id = models.CharField(max_length=200, blank=True)
    checkout_url = models.URLField(blank=True)
    gateway_payload = models.JSONField(default=dict, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True)
    private_room = models.ForeignKey(PrivateRoom, on_delete=models.SET_NULL, null=True, blank=True)
    admin_notes = models.TextField(blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.player_name} - {self.amount} G - {self.get_status_display()}"


class LocalAd(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    image = models.ImageField(upload_to='ads/', blank=True, null=True)
    link = models.URLField(blank=True)
    advertiser = models.CharField(max_length=200, blank=True)
    is_active = models.BooleanField(default=False)
    impressions = models.IntegerField(default=0)
    clicks = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class PlayerProfile(models.Model):
    player_name = models.CharField(max_length=100, unique=True)
    games_played = models.IntegerField(default=0)
    total_score = models.IntegerField(default=0)
    best_score = models.IntegerField(default=0)
    tournaments_played = models.IntegerField(default=0)
    tournaments_won = models.IntegerField(default=0)
    total_earnings = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    last_active = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-best_score']

    def __str__(self):
        return self.player_name


# ── MATCH SYSTEM (organizers, credits, matches) ──


class OrganizerProfile(models.Model):
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='organizer_profile')
    phone = models.CharField(max_length=20, blank=True)
    credit_balance = models.IntegerField(default=0, help_text='Kantite match ki rete pou kreye')
    total_matches_created = models.IntegerField(default=0)
    average_rating = models.FloatField(default=0.0)
    total_ratings = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    @property
    def active_subscription(self):
        return self.subscriptions.filter(payment_verified=True, end_date__gt=timezone.now()).first()

    def __str__(self):
        return self.user.username


class SubscriptionPlan(models.Model):
    name = models.CharField(max_length=100)
    price_per_month = models.DecimalField(max_digits=10, decimal_places=2, help_text='Pri chak mwa an Gdes')
    max_matches_per_month = models.IntegerField(default=0, help_text='0 = limit pa genyen')
    max_participants_per_match = models.IntegerField(default=100)
    max_questions_per_match = models.IntegerField(default=20, help_text='0 = limit pa genyen')
    timer_customizable = models.BooleanField(default=False)
    import_excel = models.BooleanField(default=False)
    collect_email_phone = models.BooleanField(default=False)
    public_ranking = models.BooleanField(default=True)
    export_results = models.BooleanField(default=False)
    organizer_logo = models.BooleanField(default=False)
    question_bank = models.BooleanField(default=False)
    random_questions = models.BooleanField(default=False)
    anti_cheat = models.BooleanField(default=False)
    sponsor_page = models.BooleanField(default=False)
    winner_certificate = models.BooleanField(default=False)
    pdf_report = models.BooleanField(default=False)
    stats_dashboard = models.BooleanField(default=False)
    priority_support = models.BooleanField(default=False)
    full_branding = models.BooleanField(default=False, help_text='Branding complet — men komanse ak beta')
    description = models.TextField(blank=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['price_per_month']

    def __str__(self):
        return f"{self.name} — {self.price_per_month} G/mwa"


class OrganizerSubscription(models.Model):
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name='subscriptions')
    plan = models.ForeignKey(SubscriptionPlan, on_delete=models.SET_NULL, null=True)
    start_date = models.DateTimeField(default=timezone.now)
    end_date = models.DateTimeField()
    auto_renew = models.BooleanField(default=False, help_text='Renouvle otomatikman')
    payment_verified = models.BooleanField(default=False, help_text='Admin verifye paieman abònman an')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-start_date']

    @property
    def is_active(self):
        return self.payment_verified and self.end_date > timezone.now()

    def __str__(self):
        return f"{self.organizer.user.username} → {self.plan.name} (jiska {self.end_date.strftime('%d/%m/%Y')})"


class PlanService(models.Model):
    name = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    price_min = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Pri minimòm (Gdes)')
    price_max = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Pri maksimòm (Gdes)')
    is_active = models.BooleanField(default=True)
    order = models.IntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        if self.price_max > self.price_min:
            return f"{self.name} — {self.price_min}–{self.price_max} G"
        return f"{self.name} — {self.price_min} G"


class MatchCreditPack(models.Model):
    name = models.CharField(max_length=100)
    matches_count = models.IntegerField()
    price = models.DecimalField(max_digits=10, decimal_places=2)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['price']

    def __str__(self):
        return f"{self.name} — {self.matches_count} match pou {self.price} G"


class CreditPurchase(models.Model):
    PAYMENT_METHODS = [
        ('moncash', 'MonCash'),
        ('natcash', 'NatCash'),
        ('cash', 'Lajan Kontan'),
    ]
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name='credit_purchases')
    pack = models.ForeignKey(MatchCreditPack, on_delete=models.SET_NULL, null=True)
    matches_added = models.IntegerField()
    amount_paid = models.DecimalField(max_digits=10, decimal_places=2)
    method = models.CharField(max_length=20, choices=PAYMENT_METHODS, default='moncash')
    reference = models.CharField(max_length=200, blank=True)
    payment_verified = models.BooleanField(default=False, help_text='Admin verifye paieman an')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.organizer.user.username} +{self.matches_added} match"


class Match(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Brouyon'),
        ('pending', 'Ap tann patisipan'),
        ('ready', 'Pou lanse'),
        ('in_progress', 'Ap dewoule'),
        ('completed', 'Fini'),
        ('cancelled', 'Anile'),
        ('expired', 'Ekspire'),
    ]
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name='matches')
    title = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    description = models.TextField(blank=True)
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True)
    max_participants = models.IntegerField(default=50)
    scheduled_at = models.DateTimeField(help_text='Lè pou lanse match la')
    total_questions = models.IntegerField(default=10)
    time_per_question = models.IntegerField(default=30, help_text='Segonn')
    theme = models.CharField(max_length=50, blank=True, choices=[
        ('sport', 'Sport'), ('bible', 'Bible'), ('haiti', 'Ayiti'),
        ('general', 'Kilti Jeneral'), ('science', 'Syans'), ('music', 'Mizik'),
        ('other', 'Lòt'),
    ], help_text='Tèm konkou a')
    rules = models.TextField(blank=True, help_text='Règleman konkou a (parèt nan paj patisipasyon)')
    age_limit = models.IntegerField(null=True, blank=True, help_text='Limit laj (egzanp: 18)')
    registration_end_date = models.DateTimeField(null=True, blank=True, help_text='Dat limit enskripsyon')
    quiz_duration_minutes = models.IntegerField(default=10, help_text='Durée total quiz la (minit)')
    results_delay_minutes = models.IntegerField(default=15, help_text='Minit apre fèmti pou klasman soti')
    shuffle_questions = models.BooleanField(default=True, help_text='Melanje kesyon yo')
    shuffle_answers = models.BooleanField(default=True, help_text='Melanje repons yo')
    random_per_player = models.BooleanField(default=False, help_text='Chak moun jwenn kesyon diferan (si False, tout moun menm kesyon yo)')
    entry_fee = models.DecimalField(max_digits=10, decimal_places=2, default=0, help_text='Chak patisipan peye kantite lajan sa a (Gourdes)')
    first_prize_pct = models.DecimalField(max_digits=5, decimal_places=2, default=50, help_text='Pousantaj 1ye pri')
    second_prize_pct = models.DecimalField(max_digits=5, decimal_places=2, default=30, help_text='Pousantaj 2yèm pri')
    third_prize_pct = models.DecimalField(max_digits=5, decimal_places=2, default=15, help_text='Pousantaj 3yèm pri')
    platform_fee_pct = models.DecimalField(max_digits=5, decimal_places=2, default=5, help_text='Frais/komisyon platfòm')
    organizer_share_pct = models.DecimalField(max_digits=5, decimal_places=2, default=0, help_text='Pat òganizatè a kenbe (default 0, ajiste si vle)')
    access_code = models.CharField(max_length=20, blank=True, help_text='Kòd aksè si ou vle')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    launched_at = models.DateTimeField(null=True, blank=True)
    completed_at = models.DateTimeField(null=True, blank=True)
    frozen_question_ids = models.TextField(blank=True, help_text='ID kesyon yo (separe pa vigil) si tout moun jwenn menm kesyon yo')

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Matches'

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:50]
            self.slug = f"{base}-{uuid.uuid4().hex[:8]}"
        super().save(*args, **kwargs)

    @property
    def is_training(self):
        return self.entry_fee == 0

    @property
    def is_expired(self):
        if self.status in ['completed', 'cancelled', 'expired']:
            return True
        if self.status in ['pending', 'ready'] and self.scheduled_at:
            return timezone.now() > self.scheduled_at + timedelta(hours=48)
        return False

    @property
    def close_at(self):
        if not self.scheduled_at:
            return None
        return self.scheduled_at + timedelta(minutes=self.quiz_duration_minutes)

    @property
    def results_at(self):
        if not self.close_at:
            return None
        return self.close_at + timedelta(minutes=self.results_delay_minutes)

    @property
    def approved_count(self):
        return self.participants.filter(status='approved').count()

    @property
    def pending_count(self):
        return self.participants.filter(status='pending').count()

    @property
    def finishers_count(self):
        return self.participants.filter(status='approved', score__isnull=False).count()

    @property
    def champion(self):
        return self.participants.filter(status='approved', score__isnull=False).order_by('-score', 'time_taken_seconds').first()

    @property
    def total_prize_pool(self):
        return self.entry_fee * self.approved_count

    @property
    def first_prize(self):
        return self.total_prize_pool * self.first_prize_pct / Decimal('100')

    @property
    def second_prize(self):
        return self.total_prize_pool * self.second_prize_pct / Decimal('100')

    @property
    def third_prize(self):
        return self.total_prize_pool * self.third_prize_pct / Decimal('100')

    @property
    def platform_fee(self):
        return self.total_prize_pool * self.platform_fee_pct / Decimal('100')

    @property
    def organizer_share(self):
        return self.total_prize_pool * self.organizer_share_pct / Decimal('100')

    def __str__(self):
        return self.title


class MatchParticipant(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ap tann validasyon'),
        ('approved', 'Apwouve'),
        ('rejected', 'Refize'),
        ('banned', 'Banni'),
    ]
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='participants')
    player_name = models.CharField(max_length=100)
    email = models.EmailField(max_length=254, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    token = models.CharField(max_length=64, unique=True, blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    score = models.IntegerField(null=True, blank=True)
    total_questions = models.IntegerField(default=0)
    time_taken_seconds = models.IntegerField(null=True, blank=True, help_text='Tan li pran pou fini (an segond)')
    position = models.IntegerField(null=True, blank=True)
    prize_won = models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)
    registered_at = models.DateTimeField(auto_now_add=True)
    started_at = models.DateTimeField(null=True, blank=True, help_text='Lè li kòmanse jwe')
    played_at = models.DateTimeField(null=True, blank=True)
    question_ids = models.TextField(blank=True, help_text='ID kesyon pou flow Next la')
    current_question_index = models.IntegerField(default=0)
    current_score = models.IntegerField(default=0)
    current_question_started_at = models.DateTimeField(null=True, blank=True)
    attempt_locked = models.BooleanField(default=False, help_text='Yon fwa jwè a kòmanse, li pa ka rekòmanse flow la.')
    started_ip = models.GenericIPAddressField(null=True, blank=True)
    started_user_agent = models.TextField(blank=True)
    last_activity_at = models.DateTimeField(null=True, blank=True)

    def save(self, *args, **kwargs):
        if not self.token:
            import hashlib, uuid
            self.token = hashlib.sha256(f"{uuid.uuid4()}{self.player_name}{timezone.now().timestamp()}".encode()).hexdigest()[:32]
        super().save(*args, **kwargs)

    @property
    def time_formatted(self):
        if self.time_taken_seconds is None:
            return '—'
        m = self.time_taken_seconds // 60
        s = self.time_taken_seconds % 60
        return f'{m}m {s}s'

    @property
    def unique_play_link(self):
        from django.urls import reverse
        return reverse('play_match_token', kwargs={'slug': self.match.slug, 'token': self.token})

    class Meta:
        ordering = ['-score', 'time_taken_seconds']
        unique_together = ['match', 'player_name']

    def __str__(self):
        return f"{self.player_name} - {self.match.title}"


class MatchAnswerLog(models.Model):
    participant = models.ForeignKey(MatchParticipant, on_delete=models.CASCADE, related_name='answer_logs')
    question = models.ForeignKey(Question, on_delete=models.CASCADE)
    selected_answer = models.CharField(max_length=20)
    is_correct = models.BooleanField(default=False)
    points_awarded = models.IntegerField(default=0)
    question_points = models.IntegerField(default=0)
    answered_in_seconds = models.IntegerField(default=0)
    question_index = models.IntegerField(default=0)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['participant', 'question']
        ordering = ['created_at']

    def __str__(self):
        return f"{self.participant.player_name} - {self.question_id} - {self.points_awarded} pts"


class MatchSecurityEvent(models.Model):
    participant = models.ForeignKey(MatchParticipant, on_delete=models.CASCADE, related_name='security_events')
    event_type = models.CharField(max_length=60)
    detail = models.JSONField(default=dict, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.participant.player_name} - {self.event_type}"


class OrganizerRating(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='ratings')
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name='ratings_received')
    participant_name = models.CharField(max_length=100)
    rating = models.IntegerField(help_text='Nòt 1-5')
    comment = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['match', 'participant_name']

    def __str__(self):
        return f"{self.participant_name} → {self.organizer.user.username}: {self.rating}/5"


class MatchReminder(models.Model):
    REMINDER_TYPES = [
        ('30min', '30 minit'),
        ('20min', '20 minit'),
        ('10min', '10 minit'),
        ('5min', '5 minit'),
        ('start', 'Kòmansman'),
    ]
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='reminders')
    reminder_type = models.CharField(max_length=10, choices=REMINDER_TYPES)
    sent_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ['match', 'reminder_type']
        ordering = ['-sent_at']

    def __str__(self):
        return f"{self.match.title} - {self.get_reminder_type_display()}"


class PlatformRevenue(models.Model):
    match = models.OneToOneField(Match, on_delete=models.CASCADE, related_name='revenue')
    total_collected = models.DecimalField(max_digits=12, decimal_places=2, help_text='Total lajan kolekte (patisipan × entry_fee)')
    platform_fee_amount = models.DecimalField(max_digits=12, decimal_places=2, help_text='5% pou platfòm nan')
    organizer_net = models.DecimalField(max_digits=12, decimal_places=2, help_text='Sa òganizatè a kenbe apre pri ak frais')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name_plural = 'Revni platfòm'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.match.title} — {self.platform_fee_amount} G"


class Banner(models.Model):
    POSITIONS = [
        ('top', 'Anlè (header)'),
        ('sidebar', 'Kote (sidebar)'),
        ('bottom', 'Anba (footer)'),
        ('inline', 'Entèskalè'),
    ]
    title = models.CharField(max_length=200, blank=True)
    image_url = models.URLField(blank=True, help_text='URL imaj banner la')
    link_url = models.URLField(blank=True, help_text='URL kote banner la mennen')
    position = models.CharField(max_length=10, choices=POSITIONS, default='top')
    is_active = models.BooleanField(default=False)
    sort_order = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['sort_order', '-created_at']

    def __str__(self):
        return self.title or f"Banner #{self.pk} ({self.get_position_display()})"


class Wallet(models.Model):
    STATUS_CHOICES = [
        ('active', 'Aktif'),
        ('frozen', 'Bloke'),
        ('closed', 'Fèmen'),
    ]
    user = models.OneToOneField(User, on_delete=models.CASCADE, null=True, blank=True, related_name='wallet')
    player_profile = models.OneToOneField(PlayerProfile, on_delete=models.CASCADE, null=True, blank=True, related_name='wallet')
    organizer = models.OneToOneField(OrganizerProfile, on_delete=models.CASCADE, null=True, blank=True, related_name='wallet')
    currency = models.CharField(max_length=10, default='HTG')
    balance = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-updated_at']

    def __str__(self):
        owner = self.user or self.player_profile or self.organizer
        return f"{owner} — {self.balance} {self.currency}"


class PaymentTransaction(models.Model):
    TYPE_CHOICES = [
        ('entry_fee', 'Frais entrée'),
        ('subscription', 'Abonnement'),
        ('credit_purchase', 'Achat kredi'),
        ('sponsor_payment', 'Paiement sponsor'),
        ('ad_revenue', 'Revni piblisite'),
        ('withdrawal', 'Retrait'),
        ('refund', 'Remboursement'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('processing', 'An tretman'),
        ('verified', 'Verifye'),
        ('failed', 'Echwe'),
        ('refunded', 'Ranbouse'),
        ('disputed', 'An diskisyon'),
    ]
    PROVIDER_CHOICES = [
        ('moncash', 'MonCash'),
        ('natcash', 'NatCash'),
        ('stripe', 'Stripe'),
        ('cash', 'Cash'),
        ('manual', 'Manuel'),
    ]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    player_profile = models.ForeignKey(PlayerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    participant = models.ForeignKey(MatchParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    registration = models.ForeignKey(TournamentRegistration, on_delete=models.SET_NULL, null=True, blank=True, related_name='payment_transactions')
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='transactions')
    transaction_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    provider = models.CharField(max_length=30, choices=PROVIDER_CHOICES, default='manual')
    status = models.CharField(max_length=30, choices=STATUS_CHOICES, default='pending')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    fee_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, default='HTG')
    provider_reference = models.CharField(max_length=200, blank=True, db_index=True)
    provider_order_id = models.CharField(max_length=200, blank=True, db_index=True)
    idempotency_key = models.CharField(max_length=120, null=True, blank=True, unique=True)
    payload = models.JSONField(default=dict, blank=True)
    verified_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.get_transaction_type_display()} — {self.amount} {self.currency} ({self.status})"


class LedgerEntry(models.Model):
    TYPE_CHOICES = [
        ('ENTRY_FEE', 'Frais entrée'),
        ('PLATFORM_FEE', 'Frais plateforme'),
        ('PRIZE_POOL', 'Prize pool'),
        ('PRIZE_DISTRIBUTION', 'Distribution prix'),
        ('REFUND', 'Remboursement'),
        ('ORGANIZER_REVENUE', 'Revenu organisateur'),
        ('SPONSOR_PAYMENT', 'Paiement sponsor'),
        ('AD_REVENUE', 'Revni piblisite'),
        ('WITHDRAWAL', 'Retrait'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('posted', 'Anrejistre'),
        ('void', 'Anile'),
        ('failed', 'Echwe'),
    ]
    entry_type = models.CharField(max_length=40, choices=TYPE_CHOICES)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='posted')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='HTG')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    player_profile = models.ForeignKey(PlayerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    participant = models.ForeignKey(MatchParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    registration = models.ForeignKey(TournamentRegistration, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    transaction = models.ForeignKey(PaymentTransaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='ledger_entries')
    reference = models.CharField(max_length=200, blank=True, db_index=True)
    idempotency_key = models.CharField(max_length=160, null=True, blank=True, unique=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']
        verbose_name_plural = 'Ledger entries'

    def __str__(self):
        return f"{self.entry_type} — {self.amount} {self.currency}"


class PrizePool(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Brouyon'),
        ('locked', 'Verrouillé'),
        ('distributed', 'Distribiye'),
        ('disputed', 'An diskisyon'),
    ]
    match = models.OneToOneField(Match, on_delete=models.CASCADE, null=True, blank=True, related_name='prize_pool_record')
    tournament = models.OneToOneField(Tournament, on_delete=models.CASCADE, null=True, blank=True, related_name='prize_pool_record')
    total_collected = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    platform_fee = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    prize_pool_amount = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    organizer_revenue = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, default='HTG')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    locked_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        target = self.match or self.tournament
        return f"{target} — {self.prize_pool_amount} {self.currency}"


class PrizeDistribution(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('approved', 'Apwouve'),
        ('paid', 'Peye'),
        ('held', 'Bloke'),
        ('cancelled', 'Anile'),
    ]
    prize_pool = models.ForeignKey(PrizePool, on_delete=models.CASCADE, related_name='distributions')
    participant = models.ForeignKey(MatchParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name='prize_distributions')
    registration = models.ForeignKey(TournamentRegistration, on_delete=models.SET_NULL, null=True, blank=True, related_name='prize_distributions')
    winner_name = models.CharField(max_length=120)
    rank = models.PositiveIntegerField()
    percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='approved')
    ledger_entry = models.OneToOneField(LedgerEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='prize_distribution')
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['rank', 'winner_name']
        unique_together = ['prize_pool', 'rank']

    def __str__(self):
        return f"#{self.rank} {self.winner_name} — {self.amount} HTG"


class PlatformFee(models.Model):
    match = models.OneToOneField(Match, on_delete=models.CASCADE, null=True, blank=True, related_name='platform_fee_record')
    tournament = models.OneToOneField(Tournament, on_delete=models.CASCADE, null=True, blank=True, related_name='platform_fee_record')
    ledger_entry = models.OneToOneField(LedgerEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='platform_fee_record')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    percent = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    currency = models.CharField(max_length=10, default='HTG')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        target = self.match or self.tournament
        return f"{target} — {self.amount} {self.currency}"


class OrganizerPayout(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('approved', 'Apwouve'),
        ('paid', 'Peye'),
        ('failed', 'Echwe'),
        ('cancelled', 'Anile'),
    ]
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, related_name='payouts')
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True, related_name='organizer_payouts')
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True, related_name='organizer_payouts')
    ledger_entry = models.OneToOneField(LedgerEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='organizer_payout')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    currency = models.CharField(max_length=10, default='HTG')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    payment_reference = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    paid_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.organizer} — {self.amount} {self.currency} ({self.status})"


class WithdrawalRequest(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('approved', 'Apwouve'),
        ('paid', 'Peye'),
        ('rejected', 'Refize'),
    ]
    wallet = models.ForeignKey(Wallet, on_delete=models.CASCADE, related_name='withdrawals')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    method = models.CharField(max_length=30, default='moncash')
    destination = models.CharField(max_length=200)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reference = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.wallet} — {self.amount} ({self.status})"


class Refund(models.Model):
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('approved', 'Apwouve'),
        ('paid', 'Peye'),
        ('rejected', 'Refize'),
    ]
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='refunds')
    transaction = models.ForeignKey(PaymentTransaction, on_delete=models.SET_NULL, null=True, blank=True, related_name='refunds')
    ledger_entry = models.OneToOneField(LedgerEntry, on_delete=models.SET_NULL, null=True, blank=True, related_name='refund_record')
    amount = models.DecimalField(max_digits=12, decimal_places=2)
    reason = models.TextField(blank=True)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    reference = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    processed_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Refund — {self.amount} ({self.status})"


class Dispute(models.Model):
    STATUS_CHOICES = [
        ('open', 'Ouvè'),
        ('reviewing', 'An revizyon'),
        ('resolved', 'Rezoud'),
        ('rejected', 'Refize'),
    ]
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes')
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes')
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes')
    participant = models.ForeignKey(MatchParticipant, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes')
    payment = models.ForeignKey(Payment, on_delete=models.SET_NULL, null=True, blank=True, related_name='disputes')
    title = models.CharField(max_length=200)
    description = models.TextField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    resolution = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.title} ({self.status})"


class AuditLog(models.Model):
    actor = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='audit_logs')
    action = models.CharField(max_length=120)
    target_type = models.CharField(max_length=120, blank=True)
    target_id = models.CharField(max_length=80, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.action} — {self.target_type}:{self.target_id}"


class Notification(models.Model):
    CHANNEL_CHOICES = [
        ('in_app', 'In-app'),
        ('email', 'Email'),
        ('sms', 'SMS'),
        ('whatsapp', 'WhatsApp'),
        ('push', 'Push PWA'),
    ]
    STATUS_CHOICES = [
        ('pending', 'Ap tann'),
        ('sent', 'Voye'),
        ('read', 'Li'),
        ('failed', 'Echwe'),
    ]
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    player_profile = models.ForeignKey(PlayerProfile, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.CASCADE, null=True, blank=True, related_name='notifications')
    title = models.CharField(max_length=200)
    message = models.TextField()
    channel = models.CharField(max_length=20, choices=CHANNEL_CHOICES, default='in_app')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='pending')
    link_url = models.CharField(max_length=300, blank=True)
    metadata = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    sent_at = models.DateTimeField(null=True, blank=True)
    read_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return self.title


class MatchSession(models.Model):
    participant = models.OneToOneField(MatchParticipant, on_delete=models.CASCADE, related_name='session_record')
    session_key = models.CharField(max_length=120, unique=True)
    device_fingerprint = models.CharField(max_length=200, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    is_active = models.BooleanField(default=True)
    risk_score = models.PositiveIntegerField(default=0)
    metadata = models.JSONField(default=dict, blank=True)

    class Meta:
        ordering = ['-started_at']

    def __str__(self):
        return f"{self.participant} — {self.session_key}"


class FraudFlag(models.Model):
    SEVERITY_CHOICES = [
        ('low', 'Faible'),
        ('medium', 'Moyen'),
        ('high', 'Élevé'),
    ]
    STATUS_CHOICES = [
        ('open', 'Ouvè'),
        ('reviewing', 'An revizyon'),
        ('cleared', 'Netwaye'),
        ('confirmed', 'Konfime'),
    ]
    participant = models.ForeignKey(MatchParticipant, on_delete=models.CASCADE, null=True, blank=True, related_name='fraud_flags')
    match = models.ForeignKey(Match, on_delete=models.CASCADE, null=True, blank=True, related_name='fraud_flags')
    event = models.ForeignKey(MatchSecurityEvent, on_delete=models.SET_NULL, null=True, blank=True, related_name='fraud_flags')
    flag_type = models.CharField(max_length=80)
    severity = models.CharField(max_length=20, choices=SEVERITY_CHOICES, default='low')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')
    risk_score = models.PositiveIntegerField(default=0)
    detail = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.flag_type} — {self.severity}"


class LeaderboardSnapshot(models.Model):
    match = models.ForeignKey(Match, on_delete=models.CASCADE, null=True, blank=True, related_name='leaderboard_snapshots')
    tournament = models.ForeignKey(Tournament, on_delete=models.CASCADE, null=True, blank=True, related_name='leaderboard_snapshots')
    data = models.JSONField(default=list, blank=True)
    is_final = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        target = self.match or self.tournament
        return f"{target} — {'final' if self.is_final else 'draft'}"


class SponsorCampaign(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Brouyon'),
        ('active', 'Aktif'),
        ('paused', 'Poz'),
        ('completed', 'Fini'),
    ]
    sponsor = models.ForeignKey(Sponsor, on_delete=models.CASCADE, related_name='campaigns')
    title = models.CharField(max_length=200)
    budget = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.sponsor.name} — {self.title}"


class AdPlacement(models.Model):
    POSITION_CHOICES = [
        ('homepage', 'Homepage'),
        ('match_page', 'Page match'),
        ('confirmation', 'Confirmation'),
        ('results', 'Résultats'),
        ('dashboard', 'Dashboard'),
        ('leaderboard', 'Leaderboard'),
    ]
    ad = models.ForeignKey(LocalAd, on_delete=models.CASCADE, null=True, blank=True, related_name='placements')
    banner = models.ForeignKey(Banner, on_delete=models.CASCADE, null=True, blank=True, related_name='placements')
    campaign = models.ForeignKey(SponsorCampaign, on_delete=models.SET_NULL, null=True, blank=True, related_name='placements')
    position = models.CharField(max_length=40, choices=POSITION_CHOICES)
    is_active = models.BooleanField(default=True)
    weight = models.PositiveIntegerField(default=1)
    starts_at = models.DateTimeField(null=True, blank=True)
    ends_at = models.DateTimeField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['position', '-weight', '-created_at']

    def __str__(self):
        return f"{self.position} — {self.ad or self.banner}"


class AdImpression(models.Model):
    placement = models.ForeignKey(AdPlacement, on_delete=models.CASCADE, related_name='impressions')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True)
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Impression — {self.placement_id}"


class AdClick(models.Model):
    placement = models.ForeignKey(AdPlacement, on_delete=models.CASCADE, related_name='clicks')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True)
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True)
    tournament = models.ForeignKey(Tournament, on_delete=models.SET_NULL, null=True, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"Click — {self.placement_id}"


class AIGenerationLog(models.Model):
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_generations')
    organizer = models.ForeignKey(OrganizerProfile, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_generations')
    match = models.ForeignKey(Match, on_delete=models.SET_NULL, null=True, blank=True, related_name='ai_generations')
    topic = models.CharField(max_length=200)
    prompt = models.TextField(blank=True)
    output = models.JSONField(default=dict, blank=True)
    model_name = models.CharField(max_length=100, blank=True)
    tokens_used = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"AI — {self.topic}"


class DeviceFingerprint(models.Model):
    participant = models.ForeignKey(MatchParticipant, on_delete=models.CASCADE, related_name='device_fingerprints')
    fingerprint = models.CharField(max_length=200, db_index=True)
    user_agent = models.TextField(blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    first_seen_at = models.DateTimeField(auto_now_add=True)
    last_seen_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_seen_at']

    def __str__(self):
        return self.fingerprint


class IPLog(models.Model):
    participant = models.ForeignKey(MatchParticipant, on_delete=models.CASCADE, null=True, blank=True, related_name='ip_logs')
    user = models.ForeignKey(User, on_delete=models.SET_NULL, null=True, blank=True, related_name='ip_logs')
    ip_address = models.GenericIPAddressField()
    event_type = models.CharField(max_length=80)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.ip_address} — {self.event_type}"


class RateLimitLog(models.Model):
    key = models.CharField(max_length=200, db_index=True)
    scope = models.CharField(max_length=80)
    count = models.PositiveIntegerField(default=0)
    blocked = models.BooleanField(default=False)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.scope} — {self.key}"
