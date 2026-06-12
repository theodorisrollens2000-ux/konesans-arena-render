"use client";

import {
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  CreditCard,
  Loader2,
  LogOut,
  PlusCircle,
  ShieldCheck,
  Star,
  Trophy,
  Users,
  WalletCards,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getDashboardData, logoutUser } from "@/lib/auth";
import { formatShortDate, matchStatusVariant } from "@/lib/format";
import type { DashboardMatch, DashboardPayload } from "@/lib/types";
import { cn } from "@/lib/utils";

function StatCard({
  icon: Icon,
  label,
  value,
  tone = "violet",
}: {
  icon: typeof Trophy;
  label: string;
  value: string | number;
  tone?: "violet" | "gold" | "green";
}) {
  return (
    <Card className="p-5">
      <div
        className={cn(
          "grid h-11 w-11 place-items-center rounded-2xl",
          tone === "violet" && "bg-violet-500/15 text-violet-200",
          tone === "gold" && "bg-gold/15 text-gold",
          tone === "green" && "bg-emerald-500/15 text-emerald-200",
        )}
      >
        <Icon className="h-6 w-6" />
      </div>
      <p className="mt-5 text-3xl font-black text-white">{value}</p>
      <p className="mt-1 text-sm text-slate-400">{label}</p>
    </Card>
  );
}

function MatchCard({ match }: { match: DashboardMatch }) {
  return (
    <Card className="p-5 transition hover:-translate-y-1 hover:border-violet-400/50">
      <div className="flex flex-wrap items-center gap-2">
        <Badge variant={matchStatusVariant(match.status)}>{match.statusLabel}</Badge>
        {match.isTraining ? <Badge variant="muted">Gratis</Badge> : null}
      </div>
      <div className="mt-4 flex flex-col gap-4 md:flex-row md:items-start md:justify-between">
        <div>
          <h3 className="text-xl font-black text-white">{match.title}</h3>
          <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
            {match.description || "Konkou òganizatè a pare pou patisipan yo."}
          </p>
        </div>
        <Button asChild variant="ghost">
          <Link href={`/app/matches/${match.slug}`}>
            Jere <ArrowRight className="h-4 w-4" />
          </Link>
        </Button>
      </div>

      <div className="mt-5 grid gap-3 text-sm text-slate-300 sm:grid-cols-2 lg:grid-cols-4">
        <span>👥 {match.approvedCount}/{match.maxParticipants}</span>
        <span>⏳ {match.pendingCount} ap tann</span>
        <span>✅ {match.finishersCount} fini</span>
        <span>📝 {match.totalQuestions} kesyon</span>
      </div>
      <div className="mt-4 flex flex-wrap items-center gap-3 text-xs font-bold text-slate-400">
        <span>⏱ {formatShortDate(match.scheduledAt)}</span>
        <span>💰 {match.entryFeeLabel}</span>
        <span>🏆 Pool: {match.totalPrizePoolLabel}</span>
      </div>
      {match.champion ? (
        <div className="mt-4 rounded-2xl border border-gold/20 bg-gold/10 px-4 py-3 text-sm font-bold text-gold">
          👑 {match.champion.name} — {match.champion.score}/
          {match.champion.totalQuestions} · {match.champion.timeFormatted}
        </div>
      ) : null}
    </Card>
  );
}

export default function AppHomePage() {
  const router = useRouter();
  const [data, setData] = useState<DashboardPayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getDashboardData()
      .then(setData)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Sesyon an ekspire.");
        router.replace("/login?next=/app");
      })
      .finally(() => setLoading(false));
  }, [router]);

  async function onLogout() {
    await logoutUser();
    router.replace("/");
  }

  if (loading) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center text-white">
        <Loader2 className="h-10 w-10 animate-spin text-violet-300" />
      </main>
    );
  }

  if (!data) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center px-4 text-white">
        <Card className="max-w-md p-6 text-center">
          <p className="font-black text-white">Ou bezwen konekte.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Button className="mt-5" onClick={() => router.replace("/login?next=/app")}>
            Konekte
          </Button>
        </Card>
      </main>
    );
  }

  const subscription = data.subscription;
  const maxMatches = subscription?.maxMatchesPerMonth ?? 0;
  const monthlyLabel = maxMatches
    ? `${data.stats.monthlyMatches}/${maxMatches}`
    : `${data.stats.monthlyMatches}`;

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-7xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <div className="flex items-center gap-2">
            <Button asChild className="hidden sm:inline-flex" variant="ghost">
              <a href={data.actions.dashboardUrl}>Legacy dashboard</a>
            </Button>
            <Button onClick={onLogout} variant="ghost">
              <LogOut className="h-4 w-4" />
              Dekonekte
            </Button>
          </div>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[0.9fr_1.1fr]">
          <Card className="p-6">
            <p className="text-sm font-black text-violet-300">Dashboard òganizatè</p>
            <h1 className="mt-3 text-4xl font-black text-white sm:text-5xl">
              Bon retou, {data.user.username}
            </h1>
            <p className="mt-4 max-w-2xl leading-7 text-slate-400">
              Swiv konkou ou yo, patisipan yo, kredi yo, ak plan ou nan nouvo
              frontend Next.js la.
            </p>
            <div className="mt-6 grid gap-3 sm:flex">
              <Button asChild size="lg">
                <Link href="/app/matches/new">
                  <PlusCircle className="h-5 w-5" />
                  Kreye match
                </Link>
              </Button>
              <Button asChild size="lg" variant="ghost">
                <a href={data.actions.buyCreditsUrl}>
                  <WalletCards className="h-5 w-5" />
                  Achte kredi
                </a>
              </Button>
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-start justify-between gap-4">
              <div>
                <p className="text-sm font-black text-violet-300">Plan aktyèl</p>
                <h2 className="mt-2 text-3xl font-black text-white">
                  {subscription?.planName ?? "Pa gen abònman aktif"}
                </h2>
              </div>
              <ShieldCheck className="h-9 w-9 text-emerald-300" />
            </div>
            {subscription ? (
              <div className="mt-5 grid gap-3 text-sm text-slate-300 sm:grid-cols-3">
                <span>📅 Jiska {formatShortDate(subscription.endDate)}</span>
                <span>🏟 Mwa sa: {monthlyLabel}</span>
                <span>👥 {subscription.maxParticipantsPerMatch} / match</span>
              </div>
            ) : (
              <div className="mt-5 rounded-2xl border border-gold/20 bg-gold/10 p-4 text-sm text-gold">
                Ou bezwen yon plan aktif pou kreye konkou sou nouvo workflow la.
              </div>
            )}
          </Card>
        </section>

        <section className="grid gap-4 md:grid-cols-2 xl:grid-cols-6">
          <StatCard icon={Trophy} label="Konkou kreye" value={data.stats.totalMatches} />
          <StatCard icon={Users} label="Patisipan" value={data.stats.totalParticipants} />
          <StatCard icon={CheckCircle2} label="Moun ki fini" tone="green" value={data.stats.totalFinishers} />
          <StatCard icon={CalendarClock} label="Ap tann" value={data.stats.pendingParticipants} />
          <StatCard icon={WalletCards} label="Kredi rete" tone="gold" value={data.stats.creditBalance} />
          <StatCard icon={Star} label="Nòt" value={data.stats.totalRatings ? data.stats.averageRating.toFixed(1) : "—"} />
        </section>

        <section className="grid gap-6 py-10 lg:grid-cols-[1fr_0.42fr]">
          <div>
            <div className="mb-5 flex items-end justify-between gap-4">
              <div>
                <p className="text-sm font-black text-violet-300">Konkou mwen yo</p>
                <h2 className="mt-2 text-3xl font-black text-white">Dènye match yo</h2>
              </div>
              <Button asChild variant="link">
                <Link href="/app/matches/new">Nouvo match</Link>
              </Button>
            </div>
            <div className="space-y-4">
              {data.matches.length ? (
                data.matches.map((match) => <MatchCard key={match.id} match={match} />)
              ) : (
                <Card className="p-8 text-center">
                  <Trophy className="mx-auto h-12 w-12 text-violet-300" />
                  <p className="mt-4 text-xl font-black text-white">
                    Pokenn match ankò
                  </p>
                  <p className="mt-2 text-sm text-slate-400">
                    Kreye premye konkou a epi dashboard la ap ranpli otomatikman.
                  </p>
                </Card>
              )}
            </div>
          </div>

          <aside className="space-y-6">
            <Card className="p-6">
              <p className="text-sm font-black text-violet-300">Kredi</p>
              <h2 className="mt-2 text-3xl font-black text-white">
                {data.stats.creditBalance} rete
              </h2>
              <div className="mt-5 space-y-3 text-sm text-slate-300">
                <p>✅ Achte: {data.stats.creditsPurchased}</p>
                <p>🏁 Itilize: {data.stats.creditsUsed}</p>
              </div>
              <Button asChild className="mt-6 w-full" variant="gold">
                <a href={data.actions.buyCreditsUrl}>
                  <CreditCard className="h-4 w-4" />
                  Achte kredi
                </a>
              </Button>
            </Card>

            <Card className="p-6">
              <p className="text-sm font-black text-violet-300">Dènye acha yo</p>
              <div className="mt-4 space-y-3">
                {data.creditPurchases.length ? (
                  data.creditPurchases.map((purchase) => (
                    <div
                      className="rounded-2xl border border-white/10 bg-white/[0.045] p-4"
                      key={purchase.id}
                    >
                      <div className="flex items-center justify-between gap-3">
                        <p className="font-black text-white">
                          {purchase.packName || `${purchase.matchesAdded} match`}
                        </p>
                        <Badge variant={purchase.paymentVerified ? "success" : "gold"}>
                          {purchase.paymentVerified ? "Verifye" : "Ap tann"}
                        </Badge>
                      </div>
                      <p className="mt-2 text-sm text-slate-400">
                        {purchase.amountPaidLabel} · {purchase.method}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="text-sm text-slate-400">Pa gen acha kredi ankò.</p>
                )}
              </div>
            </Card>
          </aside>
        </section>
      </div>
    </main>
  );
}
