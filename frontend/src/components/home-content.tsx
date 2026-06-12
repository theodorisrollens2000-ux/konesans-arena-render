import {
  ArrowRight,
  CalendarClock,
  Check,
  Gamepad2,
  Medal,
  ShieldCheck,
  Trophy,
  Users,
  WalletCards,
} from "lucide-react";

import { AnimatedSection } from "@/components/animated-section";
import { BottomNav } from "@/components/bottom-nav";
import { IconByName } from "@/components/icon-map";
import { Logo } from "@/components/logo";
import { Navbar } from "@/components/navbar";
import { SponsorSpotlight } from "@/components/sponsor-spotlight";
import { TournamentCard } from "@/components/tournament-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { tournamentStatusVariant } from "@/lib/format";
import { routes } from "@/lib/links";
import type { HomePayload, SponsorSpotlightItem, Tournament } from "@/lib/types";
import { cn } from "@/lib/utils";

const features = [
  {
    icon: Gamepad2,
    title: "Jwe gratis chak jou",
    text: "10 kesyon pou teste nivo w.",
    tone: "violet",
  },
  {
    icon: Users,
    title: "Defye zanmi w",
    text: "Voye link la epi wè kiyès ki pi fò.",
    tone: "orange",
  },
  {
    icon: Trophy,
    title: "Kreye konkou",
    text: "Pou klas, gwoup, legliz, ekip.",
    tone: "green",
  },
  {
    icon: Medal,
    title: "Monte nan classement",
    text: "Jwe, genyen pwen, monte nan top la.",
    tone: "gold",
  },
];

const steps = [
  {
    icon: Gamepad2,
    title: "Jwe gratis",
    text: "Teste konesans ou avan gwo match yo.",
  },
  {
    icon: CalendarClock,
    title: "Antre nan tounwa",
    text: "Chwazi konkou ki ouvè a epi enskri.",
  },
  {
    icon: WalletCards,
    title: "Peye aksè a",
    text: "Peman an valide avan room nan ouvè.",
  },
  {
    icon: Trophy,
    title: "Jwe epi genyen",
    text: "Rezilta yo klase otomatikman.",
  },
];

function HeroCard({ tournament }: { tournament: Tournament | null }) {
  if (!tournament) {
    return null;
  }

  return (
    <Card className="overflow-hidden premium-ring">
      <div
        className="relative min-h-56 bg-cover bg-center sm:min-h-64"
        style={{ backgroundImage: `url(${tournament.imageUrl})` }}
      >
        <div className="absolute inset-0 bg-gradient-to-b from-black/10 via-black/10 to-[#070817]" />
        <div className="absolute left-4 top-4 flex gap-2">
          <Badge variant={tournamentStatusVariant(tournament.status)}>
            {tournament.statusLabel}
          </Badge>
        </div>
        <Badge className="absolute right-4 top-4" variant="gold">
          Popilè
        </Badge>
      </div>

      <div className="space-y-5 p-5 sm:p-6">
        <div className="text-center">
          <h2 className="text-2xl font-black text-white">{tournament.title}</h2>
          <p className="mt-1 text-sm text-violet-200">
            Òganizatè: {tournament.organizer}
          </p>
        </div>

        <div className="grid grid-cols-3 gap-3 border-y border-white/10 py-4">
          <div>
            <p className="text-xs text-slate-400">Frè antre</p>
            <p className="font-black text-white">{tournament.entryFeeLabel}</p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Patisipan</p>
            <p className="font-black text-white">
              {tournament.participantCount} / {tournament.maxParticipants}
            </p>
          </div>
          <div>
            <p className="text-xs text-slate-400">Kòmanse</p>
            <p className="font-black text-white">{tournament.startsLabel}</p>
          </div>
        </div>

        <div className="grid grid-cols-3 gap-3 text-center text-sm font-black text-white">
          {tournament.prizes.map((prize) => (
            <div key={prize.rank}>
              <span className="mr-1">
                {prize.rank === 1 ? "🥇" : prize.rank === 2 ? "🥈" : "🥉"}
              </span>
              {prize.label}
            </div>
          ))}
        </div>

        <Button asChild className="w-full" size="lg">
          <a href={tournament.registerUrl}>
            Antre nan room nan <ArrowRight className="h-5 w-5" />
          </a>
        </Button>
      </div>
    </Card>
  );
}

function SponsorTicker({ data }: { data: HomePayload }) {
  const sponsorItems: SponsorSpotlightItem[] = data.sponsors.map((sponsor) => ({
    id: `sponsor-${sponsor.id}`,
    label: sponsor.name,
    meta: sponsor.tierLabel || "Sponsor ofisyèl",
    href: sponsor.website,
    imageUrl: sponsor.logoUrl,
  }));
  const adItems: SponsorSpotlightItem[] = data.ads.map((ad) => ({
    id: `ad-${ad.id}`,
    label: ad.title,
    meta: ad.description || ad.advertiser || "Anons ofisyèl",
    href: ad.link,
    imageUrl: ad.imageUrl,
  }));
  const placementItems: SponsorSpotlightItem[] = (data.adPlacements ?? []).map((placement) => ({
    id: `placement-${placement.id}`,
    label: placement.title,
    meta: placement.description || placement.advertiser || placement.campaign || "Anons ofisyèl",
    href: placement.link,
    imageUrl: placement.imageUrl,
    placementId: placement.id,
  }));
  const items = [...placementItems, ...sponsorItems, ...adItems];

  if (!items.length) return null;

  return (
    <AnimatedSection className="container py-6" id="sponsors">
      <div className="rounded-3xl border border-white/10 bg-white/[0.045] p-4 shadow-glass">
        <div className="mb-3 flex items-center gap-3 px-5">
          <span className="grid h-9 w-9 place-items-center rounded-2xl bg-gold/15 text-gold">
            🤝
          </span>
          <div>
            <p className="text-xs font-black uppercase tracking-[0.18em] text-violet-300">
              Sponsors
            </p>
            <p className="text-sm text-slate-400">Patnè ak anons ofisyèl yo</p>
          </div>
        </div>
        <SponsorSpotlight items={items} />
      </div>
    </AnimatedSection>
  );
}

function PracticePromo() {
  return (
    <AnimatedSection className="container py-3" id="practice">
      <Card className="relative overflow-hidden p-5 sm:p-6">
        <div className="pointer-events-none absolute -right-16 -top-20 h-56 w-56 rounded-full bg-violet-600/25 blur-3xl" />
        <div className="grid gap-5 lg:grid-cols-[1fr_auto] lg:items-center">
          <div>
            <Badge variant="gold">Pratik gratis</Badge>
            <h2 className="mt-3 text-3xl font-black text-white">
              10 kesyon pou teste nivo w.
            </h2>
            <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
              Antre rapid, reponn vit, epi eseye bat pwòp rekord ou.
            </p>
          </div>
          <div className="grid gap-3 sm:grid-cols-[auto_auto]">
            <div className="rounded-2xl border border-white/10 bg-white/[0.045] px-5 py-4">
              <Gamepad2 className="h-6 w-6 text-violet-300" />
              <p className="mt-2 text-sm font-black text-white">Jwe san peye</p>
            </div>
            <Button asChild size="lg">
              <a href={routes.play}>
                Kòmanse pratik <ArrowRight className="h-5 w-5" />
              </a>
            </Button>
          </div>
        </div>
      </Card>
    </AnimatedSection>
  );
}

export function HomeContent({ data }: { data: HomePayload }) {
  const featured = data.featuredTournament ?? data.tournaments[0] ?? null;

  return (
    <main className="arena-shell bottom-safe text-slate-100">
      <Navbar />

      <div className="container relative">
        <div className="pointer-events-none absolute left-6 top-28 h-72 w-72 rounded-full bg-violet-600/20 blur-3xl" />
        <div className="pointer-events-none absolute right-8 top-52 h-64 w-64 rounded-full bg-gold/10 blur-3xl" />
      </div>

      <section className="container grid gap-8 py-10 lg:grid-cols-[0.95fr_1.05fr] lg:items-center lg:py-16">
        <AnimatedSection className="relative z-10">
          <Badge className="mb-5" variant="default">
            🔥 {data.hero.badge}
          </Badge>
          <h1 className="max-w-2xl text-balance text-5xl font-black leading-[0.98] text-white sm:text-6xl lg:text-7xl">
            Ou panse w{" "}
            <span className="text-gold drop-shadow-[0_0_22px_rgba(249,200,70,0.25)]">
              entèlijan?
            </span>
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-8 text-slate-300">
            {data.hero.subtitle}
          </p>

          <div className="mt-8 grid gap-3 sm:flex">
            <Button asChild size="lg">
              <a href={routes.play}>
                <Gamepad2 className="h-5 w-5" />
                Jwe kounye a
              </a>
            </Button>
            <Button asChild size="lg" variant="ghost">
              <a href={routes.createContest}>
                <Trophy className="h-5 w-5 text-gold" />
                Kreye konkou
              </a>
            </Button>
          </div>

          <div className="mt-10 grid grid-cols-2 gap-3 sm:grid-cols-4">
            {data.stats.slice(0, 4).map((stat) => (
              <div
                className="glass-panel rounded-2xl p-4"
                key={`${stat.label}-${stat.valueLabel}`}
              >
                <IconByName className="h-6 w-6 text-violet-300" name={stat.icon} />
                <p className="mt-2 text-2xl font-black text-white">
                  {stat.valueLabel}
                </p>
                <p className="text-xs text-slate-400">{stat.label}</p>
              </div>
            ))}
          </div>
        </AnimatedSection>

        <AnimatedSection className="relative z-10" delay={0.08}>
          <HeroCard tournament={featured} />
        </AnimatedSection>
      </section>

      <PracticePromo />

      <AnimatedSection className="container">
        <div className="glass-panel grid gap-3 rounded-3xl p-3 md:grid-cols-4">
          {features.map((feature) => {
            const Icon = feature.icon;
            return (
              <div
                className="rounded-2xl border border-white/10 bg-white/[0.035] p-4"
                key={feature.title}
              >
                <div
                  className={cn(
                    "mb-4 grid h-12 w-12 place-items-center rounded-2xl",
                    feature.tone === "gold" && "bg-gold/15 text-gold",
                    feature.tone === "green" && "bg-emerald-500/15 text-emerald-300",
                    feature.tone === "orange" && "bg-orange-500/15 text-orange-300",
                    feature.tone === "violet" && "bg-violet-500/15 text-violet-300",
                  )}
                >
                  <Icon className="h-6 w-6" />
                </div>
                <h3 className="font-black text-white">{feature.title}</h3>
                <p className="mt-1 text-sm text-slate-400">{feature.text}</p>
              </div>
            );
          })}
        </div>
      </AnimatedSection>

      <AnimatedSection className="container py-12" id="tournaments">
        <div className="mb-6 flex items-end justify-between gap-4">
          <div>
            <p className="text-sm font-black text-violet-300">🏁 Tounwa</p>
            <h2 className="mt-2 text-3xl font-black text-white">
              Tounwa kap vini
            </h2>
          </div>
          <Button asChild variant="link">
            <a href={routes.tournaments}>
              Wè tout <ArrowRight className="h-4 w-4" />
            </a>
          </Button>
        </div>
        <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
          {data.tournaments.map((tournament) => (
            <TournamentCard key={tournament.id} tournament={tournament} />
          ))}
        </div>
      </AnimatedSection>

      <AnimatedSection className="container grid gap-6 py-4 lg:grid-cols-[1fr_0.45fr]" id="how">
        <div>
          <div className="mb-8">
            <p className="text-sm font-black text-violet-300">🚀 Kijan</p>
            <h2 className="mt-2 text-3xl font-black text-white">
              Kijan li mache?
            </h2>
          </div>
          <div className="grid gap-5 md:grid-cols-4">
            {steps.map((step, index) => {
              const Icon = step.icon;
              return (
                <div className="relative text-center" key={step.title}>
                  <div className="mx-auto grid h-20 w-20 place-items-center rounded-3xl border border-violet-400/20 bg-violet-500/10 text-violet-300 shadow-glow">
                    <Icon className="h-9 w-9" />
                  </div>
                  <span className="mx-auto -mt-3 grid h-8 w-8 place-items-center rounded-full bg-primary text-sm font-black text-white">
                    {index + 1}
                  </span>
                  <h3 className="mt-3 font-black text-white">{step.title}</h3>
                  <p className="mt-2 text-sm leading-6 text-slate-400">{step.text}</p>
                </div>
              );
            })}
          </div>
        </div>

        <Card className="p-6">
          <div className="flex items-center gap-3">
            <ShieldCheck className="h-8 w-8 text-emerald-300" />
            <h3 className="text-2xl font-black text-emerald-300">
              100% Sekirize
            </h3>
          </div>
          <div className="mt-5 space-y-3 text-sm text-slate-200">
            {[
              "Peman valide avan aksè",
              "Kòd inik pou chak jwè",
              "Kesyon ak repons melanje",
              "Classement otomatik",
            ].map((item) => (
              <p className="flex items-center gap-2" key={item}>
                <Check className="h-4 w-4 text-emerald-300" />
                {item}
              </p>
            ))}
          </div>
        </Card>
      </AnimatedSection>

      <AnimatedSection className="container py-12" id="organizers">
        <div className="glass-panel grid gap-6 overflow-hidden rounded-3xl p-5 md:grid-cols-[0.8fr_1.2fr] md:items-center">
          <div
            className="min-h-48 rounded-2xl bg-cover bg-center"
            style={{ backgroundImage: `url(${data.hero.imageUrl})` }}
          />
          <div>
            <Badge variant="gold">Pou òganizatè yo</Badge>
            <h2 className="mt-4 text-3xl font-black text-white">
              Kreye konkou ou an 5 minit
            </h2>
            <p className="mt-3 max-w-2xl text-slate-300">
              Ajoute patisipan yo, valide peman yo, mete kesyon yo, epi lanse
              quiz la nan lè ou vle.
            </p>
            <Button asChild className="mt-6" size="lg">
              <a href={routes.createContest}>
                Kreye kounye a <ArrowRight className="h-5 w-5" />
              </a>
            </Button>
          </div>
        </div>
      </AnimatedSection>

      <SponsorTicker data={data} />

      <AnimatedSection className="container py-12" id="leaderboard">
        <Card className="p-6">
          <p className="text-sm font-black text-violet-300">🏆 Top jwè yo</p>
          <h2 className="mt-3 text-3xl font-black text-white">
            Pi bon pèfòmans yo
          </h2>
          <div className="mt-6 space-y-3">
            {data.leaderboard.map((player) => (
              <a
                className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.055] px-4 py-3"
                href={`/players/${encodeURIComponent(player.name)}`}
                key={`${player.rank}-${player.name}`}
              >
                <div className="flex items-center gap-4">
                  <span
                    className={cn(
                      "grid h-9 w-9 place-items-center rounded-full text-sm font-black",
                      player.rank === 1
                        ? "bg-gold text-slate-950"
                        : "bg-violet-500/20 text-violet-100",
                    )}
                  >
                    #{player.rank}
                  </span>
                  <span className="font-black text-white">{player.name}</span>
                </div>
                <span className="text-sm font-bold text-slate-300">
                  {player.bestScore} pwen • {player.gamesPlayed} jwèt
                </span>
              </a>
            ))}
          </div>
          <Button asChild className="mt-6" variant="link">
            <a href={routes.leaderboard}>
              Wè tout classement <ArrowRight className="h-4 w-4" />
            </a>
          </Button>
        </Card>
      </AnimatedSection>

      <footer className="border-t border-white/10 py-10">
        <div className="container grid gap-8 md:grid-cols-[1fr_2fr]">
          <div>
            <Logo />
            <p className="mt-4 max-w-sm text-sm leading-6 text-slate-400">
              Jwe ak konesans. Genyen ak kapasite.
            </p>
          </div>
          <div className="grid gap-6 sm:grid-cols-3">
            {[
              ["Platfòm", "Akèy", "Jwe", "Tounwa"],
              ["Òganizatè", "Kreye konkou", "Dashboard"],
              ["Legal", "Kondisyon", "Konfidansyalite", "Kontak"],
            ].map(([title, ...links]) => (
              <div key={title}>
                <h3 className="font-black text-white">{title}</h3>
                <div className="mt-3 space-y-2 text-sm text-slate-400">
                  {links.map((link) => (
                    <p key={link}>{link}</p>
                  ))}
                </div>
              </div>
            ))}
          </div>
        </div>
      </footer>

      <BottomNav />
    </main>
  );
}
