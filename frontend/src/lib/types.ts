export type Prize = {
  rank: number;
  label: string;
  amount: number;
};

export type Category = {
  id: number;
  name: string;
  slug: string;
  icon: string;
};

export type Tournament = {
  id: number;
  title: string;
  slug: string;
  status: string;
  statusLabel: string;
  statusClass: string;
  category: Category | null;
  organizer: string;
  entryFee: number;
  entryFeeLabel: string;
  maxParticipants: number;
  participantCount: number;
  dateEvent: string;
  dateLabel: string;
  timeLabel: string;
  startsLabel: string;
  totalQuestions: number;
  timePerQuestion: number;
  prizes: Prize[];
  imageUrl: string;
  detailUrl: string;
  registerUrl: string;
  actionLabel: string;
  description?: string;
};

export type TournamentListPayload = {
  results: Tournament[];
};

export type TournamentDetailPayload = Tournament & {
  sponsors: Sponsor[];
};

export type LeaderboardPayload = {
  results: LeaderboardPlayer[];
};

export type Stat = {
  label: string;
  value: number;
  valueLabel: string;
  icon: string;
};

export type LeaderboardPlayer = {
  rank: number;
  name: string;
  bestScore: number;
  gamesPlayed: number;
  totalEarnings: number;
  totalEarningsLabel: string;
};

export type Sponsor = {
  id: number;
  name: string;
  tier: string;
  tierLabel: string;
  website: string;
  logoUrl: string;
};

export type Plan = {
  id: number;
  name: string;
  title: string;
  icon: string;
  featured: boolean;
  price: number;
  priceLabel: string;
  maxMatchesPerMonth: number;
  maxParticipantsPerMatch: number;
  features: string[];
};

export type LocalAd = {
  id: number;
  title: string;
  description: string;
  advertiser: string;
  link: string;
  imageUrl: string;
};

export type AdPlacement = {
  id: number;
  position: string;
  title: string;
  description: string;
  advertiser: string;
  link: string;
  imageUrl: string;
  campaign: string;
};

export type SponsorSpotlightItem = {
  id: string;
  label: string;
  meta: string;
  href?: string;
  imageUrl?: string;
  placementId?: number;
};

export type PlayerProfilePayload = {
  name: string;
  gamesPlayed: number;
  totalScore: number;
  bestScore: number;
  tournamentsPlayed: number;
  tournamentsWon: number;
  totalEarnings: number;
  totalEarningsLabel: string;
  createdAt: string;
  lastActive: string;
  recentQuizzes: {
    id: number;
    score: number;
    totalQuestions: number;
    createdAt: string;
  }[];
  tournaments: {
    id: number;
    title: string;
    slug: string;
    status: string;
    statusLabel: string;
    score: number | null;
    totalQuestions: number;
    registeredAt: string;
    detailUrl: string;
  }[];
  matches: {
    id: number;
    title: string;
    slug: string;
    status: string;
    statusLabel: string;
    score: number | null;
    totalQuestions: number;
    timeFormatted: string;
    prizeWonLabel: string;
    registeredAt: string;
    detailUrl: string;
  }[];
};

export type OrganizerProfile = {
  phone: string;
  creditBalance: number;
  totalMatchesCreated: number;
  averageRating: number;
  totalRatings: number;
  activeSubscription: {
    plan: string;
    endDate: string;
  } | null;
};

export type User = {
  id: number;
  username: string;
  email: string;
  firstName: string;
  lastName: string;
  isStaff: boolean;
  organizerProfile: OrganizerProfile;
};

export type DashboardSubscription = {
  id: number;
  planName: string;
  planPriceLabel: string;
  startDate: string;
  endDate: string;
  autoRenew: boolean;
  maxMatchesPerMonth: number;
  maxParticipantsPerMatch: number;
  maxQuestionsPerMatch: number;
} | null;

export type DashboardMatch = {
  id: number;
  title: string;
  slug: string;
  description: string;
  status: string;
  statusLabel: string;
  category: Category | null;
  theme: string;
  isTraining: boolean;
  entryFee: number;
  entryFeeLabel: string;
  maxParticipants: number;
  approvedCount: number;
  pendingCount: number;
  finishersCount: number;
  totalQuestions: number;
  timePerQuestion: number;
  scheduledAt: string;
  closeAt: string;
  resultsAt: string;
  createdAt: string;
  totalPrizePool: number;
  totalPrizePoolLabel: string;
  platformFeeLabel: string;
  champion: {
    name: string;
    score: number | null;
    totalQuestions: number;
    timeTakenSeconds: number | null;
    timeFormatted: string;
    prizeWonLabel: string;
  } | null;
  detailUrl: string;
  joinUrl: string;
  importUrl: string;
};

export type CreditPurchase = {
  id: number;
  packName: string;
  matchesAdded: number;
  amountPaid: number;
  amountPaidLabel: string;
  method: string;
  reference: string;
  paymentVerified: boolean;
  createdAt: string;
};

export type DashboardPayload = {
  user: User;
  profile: OrganizerProfile;
  subscription: DashboardSubscription;
  stats: {
    totalMatches: number;
    completedMatches: number;
    totalParticipants: number;
    pendingParticipants: number;
    totalFinishers: number;
    creditBalance: number;
    creditsPurchased: number;
    creditsUsed: number;
    averageRating: number;
    totalRatings: number;
    monthlyMatches: number;
  };
  matches: DashboardMatch[];
  plans: Plan[];
  creditPurchases: CreditPurchase[];
  actions: {
    createMatchUrl: string;
    buyCreditsUrl: string;
    dashboardUrl: string;
    loginUrl: string;
  };
};

export type CeoStat = {
  label: string;
  value: number | string;
  valueLabel: string;
  icon: string;
  tone: "violet" | "gold" | "green" | "red";
};

export type CeoPaymentItem = {
  source: "payment" | "credit_purchase";
  id: number;
  title: string;
  owner: string;
  amount: number;
  amountLabel: string;
  method: string;
  reference: string;
  status: string;
  statusLabel: string;
  createdAt: string;
  context: string;
};

export type CeoOrganizer = {
  id: number;
  username: string;
  email: string;
  phone: string;
  creditBalance: number;
  totalMatchesCreated: number;
  matchesCount: number;
  activePlan: string;
  createdAt: string;
};

export type CeoFraudFlag = {
  id: number;
  type: string;
  severity: string;
  status: string;
  riskScore: number;
  playerName: string;
  matchTitle: string;
  matchSlug: string;
  createdAt: string;
};

export type CeoSponsor = {
  id: number;
  name: string;
  tier: string;
  tierLabel: string;
  isActive: boolean;
  amountPaid: number;
  amountPaidLabel: string;
  createdAt: string;
};

export type CeoPlan = {
  id: number;
  name: string;
  priceLabel: string;
  isActive: boolean;
  maxMatchesPerMonth: number;
  maxParticipantsPerMatch: number;
  maxQuestionsPerMatch: number;
};

export type CeoCategory = Category & {
  questionCount: number;
  readyForPractice: boolean;
};

export type CeoAuditLog = {
  id: number;
  actor: string;
  action: string;
  targetType: string;
  targetId: string;
  createdAt: string;
};

export type CeoMatch = DashboardMatch & {
  organizer: {
    username: string;
    email: string;
    phone: string;
  };
  fraudFlags: number;
  answerLogs: number;
  securityEvents: number;
};

export type CeoTransaction = {
  id: number;
  type: string;
  typeLabel: string;
  provider: string;
  status: string;
  statusLabel: string;
  owner: string;
  target: string;
  amount: number;
  amountLabel: string;
  feeAmount: number;
  feeAmountLabel: string;
  reference: string;
  createdAt: string;
  updatedAt: string;
};

export type CeoWallet = {
  id: number;
  owner: string;
  ownerType: string;
  status: string;
  statusLabel: string;
  balance: number;
  balanceLabel: string;
  currency: string;
  updatedAt: string;
};

export type CeoWithdrawal = {
  id: number;
  owner: string;
  amount: number;
  amountLabel: string;
  method: string;
  destination: string;
  status: string;
  statusLabel: string;
  reference: string;
  createdAt: string;
  processedAt: string;
};

export type CeoRefund = {
  id: number;
  owner: string;
  amount: number;
  amountLabel: string;
  reason: string;
  status: string;
  statusLabel: string;
  reference: string;
  createdAt: string;
  processedAt: string;
};

export type CeoDispute = {
  id: number;
  title: string;
  user: string;
  target: string;
  status: string;
  statusLabel: string;
  createdAt: string;
  resolvedAt: string;
};

export type CeoTournament = {
  id: number;
  title: string;
  slug: string;
  status: string;
  statusLabel: string;
  entryFeeLabel: string;
  participants: number;
  maxParticipants: number;
  totalPrizesLabel: string;
  dateEvent: string;
  sponsors: number;
};

export type CeoRoom = {
  id: number;
  name: string;
  slug: string;
  creator: string;
  planType: string;
  planLabel: string;
  priceLabel: string;
  participantFeeLabel: string;
  scores: number;
  maxMembers: number;
  isActive: boolean;
  isExpired: boolean;
  createdAt: string;
};

export type CeoAiGeneration = {
  id: number;
  user: string;
  organizer: string;
  matchTitle: string;
  topic: string;
  modelName: string;
  tokensUsed: number;
  createdAt: string;
};

export type CeoSecurityEvent = {
  id: number;
  eventType: string;
  playerName: string;
  matchTitle: string;
  matchSlug: string;
  ipAddress: string;
  createdAt: string;
};

export type CeoNotification = {
  id: number;
  owner: string;
  title: string;
  channel: string;
  status: string;
  statusLabel: string;
  createdAt: string;
  sentAt: string;
};

export type CeoDashboardPayload = {
  user: User;
  generatedAt: string;
  stats: CeoStat[];
  finance: {
    verifiedPaymentsTotal: number;
    verifiedPaymentsTotalLabel: string;
    verifiedCreditTotal: number;
    verifiedCreditTotalLabel: string;
    platformFeesTotal: number;
    platformFeesTotalLabel: string;
    prizeDistributedTotal: number;
    prizeDistributedTotalLabel: string;
    ledgerEntries: number;
    pendingPayouts: number;
    pendingWithdrawals: number;
    pendingRefunds: number;
  };
  moneyOps: {
    transactions: number;
    transactionsTotal: number;
    transactionsTotalLabel: string;
    verifiedTransactionsTotal: number;
    verifiedTransactionsTotalLabel: string;
    pendingTransactionsTotal: number;
    pendingTransactionsTotalLabel: string;
    monthTransactionsTotal: number;
    monthTransactionsTotalLabel: string;
    wallets: number;
    walletBalanceTotal: number;
    walletBalanceTotalLabel: string;
    frozenWallets: number;
    prizePools: number;
    lockedPrizePools: number;
    distributedPrizePools: number;
    prizePoolTotal: number;
    prizePoolTotalLabel: string;
    pendingDistributions: number;
    paidDistributions: number;
  };
  operations: {
    totalMatches: number;
    completedMatches: number;
    totalParticipants: number;
    approvedParticipants: number;
    pendingParticipants: number;
    practiceSessions: number;
    tournaments: number;
    activeSubscriptions: number;
    openDisputes: number;
  };
  growth: {
    sponsors: number;
    activeSponsors: number;
    activeAds: number;
    campaigns: number;
    adPlacements: number;
    adImpressions: number;
    adClicks: number;
    banners: number;
    activeBanners: number;
    sponsorBudgetTotal: number;
    sponsorBudgetTotalLabel: string;
  };
  today: {
    newUsers: number;
    newParticipants: number;
    payments: number;
    paymentsTotal: number;
    paymentsTotalLabel: string;
    securityEvents: number;
    aiGenerations: number;
  };
  integrity: {
    matchSessions: number;
    activeSessions: number;
    flaggedSessions: number;
    deviceFingerprints: number;
    ipLogs: number;
    rateLimitLogs: number;
    blockedRateLimits: number;
    securityEvents: number;
    answerLogs: number;
  };
  content: {
    questions: number;
    categories: number;
    aiGenerations: number;
    practiceSessions: number;
    completedPracticeSessions: number;
    officialScores: number;
  };
  support: {
    notifications: number;
    pendingNotifications: number;
    failedNotifications: number;
    unansweredNotifications: number;
    openDisputes: number;
    resolvedDisputes: number;
  };
  pendingPayments: CeoPaymentItem[];
  matches: CeoMatch[];
  organizers: CeoOrganizer[];
  topOrganizers: CeoOrganizer[];
  fraudFlags: CeoFraudFlag[];
  sponsors: CeoSponsor[];
  plans: CeoPlan[];
  categories: CeoCategory[];
  transactions: CeoTransaction[];
  wallets: CeoWallet[];
  withdrawals: CeoWithdrawal[];
  refunds: CeoRefund[];
  disputes: CeoDispute[];
  tournaments: CeoTournament[];
  rooms: CeoRoom[];
  aiGenerations: CeoAiGeneration[];
  securityEvents: CeoSecurityEvent[];
  notifications: CeoNotification[];
  audit: CeoAuditLog[];
  system: {
    staffOnlyApi: boolean;
    publicNavigation: string;
    publicLinks: boolean;
    frontendRoute: string;
    apiPrefix: string;
    environment: string;
    debug: boolean;
    mediaUrl: string;
    staticUrl: string;
  };
};

export type MatchTheme = {
  value: string;
  label: string;
};

export type MatchCreateCategory = Category & {
  questionCount: number;
};

export type MatchCreateOptions = {
  canCreate: boolean;
  reason: string;
  creditBalance: number;
  monthlyMatches: number;
  subscription: DashboardSubscription;
  limits: {
    maxMatchesPerMonth: number;
    maxParticipantsPerMatch: number;
    maxQuestionsPerMatch: number;
    platformFeePct: number;
  };
  categories: MatchCreateCategory[];
  themes: MatchTheme[];
  defaults: {
    maxParticipants: number;
    totalQuestions: number;
    timePerQuestion: number;
    quizDurationMinutes: number;
    resultsDelayMinutes: number;
    entryFee: number;
    firstPrizePct: number;
    secondPrizePct: number;
    thirdPrizePct: number;
    platformFeePct: number;
  };
};

export type CreateMatchInput = {
  title: string;
  description?: string;
  categoryId?: number | "";
  theme?: string;
  maxParticipants: number;
  scheduledAt: string;
  registrationEndDate?: string;
  totalQuestions: number;
  timePerQuestion: number;
  quizDurationMinutes: number;
  resultsDelayMinutes: number;
  entryFee: number;
  firstPrizePct: number;
  secondPrizePct: number;
  thirdPrizePct: number;
  accessCode?: string;
  ageLimit?: number | "";
  rules?: string;
  generatedQuestions?: GeneratedQuestion[];
};

export type CreateMatchPayload = {
  match: DashboardMatch;
  dashboard: {
    creditBalance: number;
    totalMatchesCreated: number;
  };
};

export type GeneratedQuestion = {
  text: string;
  optionA: string;
  optionB: string;
  optionC: string;
  optionD: string;
  correctAnswer: "a" | "b" | "c" | "d";
  difficulty: "fasil" | "mwayen" | "difisil";
  points: 20 | 30 | 50 | 100;
  timeLimit: number;
  explanation: string;
};

export type QuestionAssistantPayload = {
  topic: string;
  questions: GeneratedQuestion[];
  recommendedTimePerQuestion: number;
  recommendedQuizDurationMinutes: number;
  totalPoints: number;
  note: string;
};

export type MatchParticipant = {
  id: number;
  playerName: string;
  email: string;
  phone: string;
  status: string;
  statusLabel: string;
  score: number | null;
  totalQuestions: number;
  timeTakenSeconds: number | null;
  timeFormatted: string;
  position: number | null;
  prizeWon: number;
  prizeWonLabel: string;
  registeredAt: string;
  startedAt: string;
  playedAt: string;
  playUrl: string;
  resultUrl: string;
  confirmationUrl: string;
};

export type PlayQuestionOption = {
  key: "a" | "b" | "c" | "d";
  text: string;
};

export type PlayQuestion = {
  id: number;
  text: string;
  difficulty: string;
  points: number;
  time_limit: number;
  options: PlayQuestionOption[];
};

export type PlayerMatchState = {
  status: string;
  questionIndex: number;
  total: number;
  maxScore: number;
  score: number;
  resultUrl: string;
  playUrl: string;
  canPlay: boolean;
  question?: PlayQuestion;
};

export type PlayerMatchPayload = PublicMatchPayload & {
  participant: MatchParticipant;
  state: PlayerMatchState;
  question?: PlayQuestion;
  questionIndex?: number;
  total?: number;
  maxScore?: number;
  score?: number;
};

export type PlayerStartResult = PlayerMatchPayload & {
  done?: boolean;
  redirectUrl?: string;
};

export type PlayerAnswerResult = {
  correct?: boolean;
  correct_answer?: string;
  explanation?: string;
  points_awarded?: number;
  question_points?: number;
  answered_in?: number;
  time_limit?: number;
  score?: number;
  done: boolean;
  redirectUrl?: string;
  nextQuestion?: PlayQuestion;
  questionIndex?: number;
  total?: number;
  detail?: string;
};

export type PracticeCategory = Category & {
  questionCount: number;
  ready: boolean;
};

export type PracticeHistoryItem = {
  sessionId: string;
  score: number;
  maxScore: number;
  total: number;
  category: Category | null;
  createdAt: string;
};

export type PracticeOptionsPayload = {
  questionCount: number;
  categories: PracticeCategory[];
  history: PracticeHistoryItem[];
  bestScore: number;
  attempts: number;
  note: string;
};

export type PracticeSessionPayload = {
  sessionId: string;
  playerName: string;
  category: Category | null;
  status: "active" | "completed";
  score: number;
  questionIndex: number;
  total: number;
  maxScore: number;
  createdAt: string;
  official: false;
  countsForLeaderboard: false;
  note: string;
  question?: PlayQuestion;
};

export type PracticeAnswerResult = PlayerAnswerResult &
  Partial<PracticeSessionPayload> & {
    nextQuestion?: PlayQuestion;
    maxScore?: number;
  };

export type PracticeHistoryPayload = {
  playerName: string;
  results: PracticeHistoryItem[];
  bestScore: number;
  attempts: number;
  countsForLeaderboard: false;
};

export type PlayerMatchResultPayload = PublicMatchPayload & {
  participant: MatchParticipant;
  ranking: MatchParticipant[];
  champion: MatchParticipant | null;
  resultsReleased: boolean;
  finalAt: string;
  message: string;
};

export type PrizeDistribution = {
  rank: number;
  percent: number;
  amount: number;
  label: string;
};

export type MatchPrizeSummary = {
  totalPrizePool: number;
  totalPrizePoolLabel: string;
  platformFee: number;
  platformFeeLabel: string;
  organizerShare: number;
  organizerShareLabel: string;
  distribution: PrizeDistribution[];
};

export type MatchOrganizer = {
  username: string;
  averageRating: number;
  totalRatings: number;
};

export type MatchDetail = DashboardMatch & {
  rules: string;
  ageLimit: number | null;
  registrationEndDate: string;
  quizDurationMinutes: number;
  resultsDelayMinutes: number;
  firstPrizePct: number;
  secondPrizePct: number;
  thirdPrizePct: number;
  platformFeePct: number;
  accessCode?: string;
  hasAccessCode?: boolean;
  organizer: MatchOrganizer;
  prizes: MatchPrizeSummary;
};

export type ManagedMatchPayload = {
  match: MatchDetail;
  participants: MatchParticipant[];
  actions: {
    joinUrl: string;
    launchUrl: string;
    exportUrl: string;
    importUrl: string;
  };
};

export type PublicMatchPayload = {
  match: MatchDetail;
  canRegister: boolean;
  canPlay: boolean;
  registrationClosed: boolean;
  serverNow: string;
  registered?: boolean;
  participant?: MatchParticipant;
  message?: string;
};

export type JoinMatchInput = {
  action?: "register" | "play";
  playerName: string;
  email?: string;
  phone?: string;
  accessCode?: string;
};

export type JoinMatchResult = PublicMatchPayload & {
  redirectUrl?: string;
  confirmationUrl?: string;
  participant?: MatchParticipant;
};

export type HomePayload = {
  hero: {
    badge: string;
    headline: string;
    subtitle: string;
    imageUrl: string;
  };
  stats: Stat[];
  featuredTournament: Tournament | null;
  tournaments: Tournament[];
  leaderboard: LeaderboardPlayer[];
  sponsors: Sponsor[];
  plans: Plan[];
  categories: Category[];
  ads: LocalAd[];
  adPlacements?: AdPlacement[];
};
