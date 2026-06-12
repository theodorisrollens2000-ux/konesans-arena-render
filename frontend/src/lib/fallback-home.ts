import type { HomePayload } from "@/lib/types";

export const fallbackHome: HomePayload = {
  hero: {
    badge: "Jwèt konesans konpetitif",
    headline: "Ou panse w entèlijan?",
    subtitle:
      "Defye zanmi w, reponn kesyon, monte nan classement epi genyen prim an goud.",
    imageUrl: "http://127.0.0.1:8000/static/img/arena/hero-trophy-real.png",
  },
  stats: [
    { label: "Jwè aktif", value: 4, valueLabel: "4", icon: "Users" },
    { label: "Konkou kreye", value: 5, valueLabel: "5", icon: "Trophy" },
    { label: "Prim disponib", value: 42000, valueLabel: "42 000 G", icon: "Banknote" },
    { label: "Transparan", value: 100, valueLabel: "100%", icon: "ShieldCheck" },
    { label: "Sipò disponib", value: 24, valueLabel: "24/7", icon: "Headphones" },
  ],
  featuredTournament: null,
  tournaments: [
    {
      id: 1,
      title: "Konesans Battle — Edisyon 3",
      slug: "konesans-battle-edisyon-3",
      status: "open",
      statusLabel: "Enskripsyon ouvè",
      statusClass: "status-open",
      category: null,
      organizer: "DigiSchool Ayiti",
      entryFee: 50,
      entryFeeLabel: "50 G",
      maxParticipants: 1000,
      participantCount: 245,
      dateEvent: new Date().toISOString(),
      dateLabel: "Jodi a",
      timeLabel: "8:00 PM",
      startsLabel: "2h 45m",
      totalQuestions: 20,
      timePerQuestion: 30,
      prizes: [
        { rank: 1, label: "5 000 G", amount: 5000 },
        { rank: 2, label: "3 000 G", amount: 3000 },
        { rank: 3, label: "1 500 G", amount: 1500 },
      ],
      imageUrl: "http://127.0.0.1:8000/static/img/arena/card-battle-real.png",
      detailUrl: "http://127.0.0.1:8000/tournoi/konesans-battle-edisyon-3/",
      registerUrl:
        "http://127.0.0.1:8000/tournoi/konesans-battle-edisyon-3/enskripsyon/",
      actionLabel: "Antre",
    },
  ],
  leaderboard: [
    { rank: 1, name: "Jean", bestScore: 19, gamesPlayed: 2, totalEarnings: 0, totalEarningsLabel: "0 G" },
    { rank: 2, name: "Ruth", bestScore: 18, gamesPlayed: 3, totalEarnings: 0, totalEarningsLabel: "0 G" },
    { rank: 3, name: "Carl", bestScore: 17, gamesPlayed: 1, totalEarnings: 0, totalEarningsLabel: "0 G" },
  ],
  sponsors: [
    { id: 1, name: "DigiSchool Ayiti", tier: "principal", tierLabel: "Prensipal", website: "", logoUrl: "" },
    { id: 2, name: "EducaPlus", tier: "petit", tierLabel: "Ofisyèl", website: "", logoUrl: "" },
    { id: 3, name: "Foot Passion", tier: "petit", tierLabel: "Ofisyèl", website: "", logoUrl: "" },
    { id: 4, name: "Bible Life", tier: "petit", tierLabel: "Ofisyèl", website: "", logoUrl: "" },
    { id: 5, name: "Kafe Pwo", tier: "petit", tierLabel: "Ofisyèl", website: "", logoUrl: "" },
  ],
  plans: [
    { id: 1, name: "Starter", title: "Ti Pak", icon: "Rocket", featured: false, price: 50, priceLabel: "50 G", maxMatchesPerMonth: 5, maxParticipantsPerMatch: 100, features: ["5 match / mwa", "Jiska 100 patisipan", "Jiska 20 kesyon", "Sipò estanda"] },
    { id: 2, name: "Mwayen", title: "Mwayen Pak", icon: "Crown", featured: true, price: 100, priceLabel: "100 G", maxMatchesPerMonth: 15, maxParticipantsPerMatch: 1000, features: ["15 match / mwa", "Jiska 1000 patisipan", "Kesyon avanse", "Sipò rapid"] },
    { id: 3, name: "Pro", title: "Gwo Pak", icon: "Gem", featured: false, price: 150, priceLabel: "150 G", maxMatchesPerMonth: 45, maxParticipantsPerMatch: 5000, features: ["45 match / mwa", "Jiska 5000 patisipan", "Tout opsyon kesyon", "Sipò priyorite"] },
  ],
  categories: [],
  ads: [
    {
      id: 1,
      title: "Formation Enfòmatik — Aplike kounye a!",
      description: "Aprann HTML, CSS, Python ak Django.",
      advertiser: "DigiSchool",
      link: "",
      imageUrl: "",
    },
  ],
};
