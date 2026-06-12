import {
  ArrowLeft,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Medal,
  ShieldCheck,
  Trophy,
  Users,
} from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Navbar } from "@/components/navbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getTournamentDetail } from "@/lib/api";
import { fallbackHome } from "@/lib/fallback-home";
import { tournamentStatusVariant } from "@/lib/format";
import type { TournamentDetailPayload } from "@/lib/types";

export const dynamic = "force-dynamic";

async function loadTournament(slug: string): Promise<TournamentDetailPayload | null> {
  try {
    return await getTournamentDetail(slug);
  } catch {
    const fallback = fallbackHome.tournaments.find((item) => item.slug === slug);
    return fallback ? { ...fallback, sponsors: [] } : null;
  }
}

export default async function TournamentDetailPage({
  params,
}: {
  params: Promise<{ slug: string }>;
}) {
  const { slug } = await params;
  const tournament = await loadTournament(slug);

  if (!tournament) {
    notFound();
  }

  const progress = tournament.maxParticipants
    ? Math.min(100, Math.round((tournament.participantCount / tournament.maxParticipants) * 100))
    : 0;

  return (
    <main className="arena-shell min-h-screen text-white">
      <Navbar />

      <section className="container grid gap-8 py-10 lg:grid-cols-[1fr_0.42fr] lg:items-start">
        <div>
          <Button asChild size="sm" variant="ghost">
            <Link href="/tournaments">
              <ArrowLeft className="h-4 w-4" />
              Tout tounwa
            </Link>
          </Button>

          <Card className="mt-6 overflow-hidden">
            <div
              className="relative min-h-80 bg-cover bg-center"
              style={{ backgroundImage: `url(${tournament.imageUrl})` }}
            >
              <div className="absolute inset-0 bg-gradient-to-b from-black/10 via-black/20 to-[#070817]" />
              <div className="absolute left-5 top-5 flex flex-wrap gap-2">
                <Badge variant={tournamentStatusVariant(tournament.status)}>
                  {tournament.statusLabel}
                </Badge>
                {tournament.category ? (
                  <Badge variant="default">{tournament.category.name}</Badge>
                ) : null}
              </div>
            </div>

            <div className="p-6 sm:p-8">
              <p className="text-sm font-black text-violet-300">
                Òganizatè: {tournament.organizer}
              </p>
              <h1 className="mt-3 text-4xl font-black leading-tight sm:text-6xl">
                {tournament.title}
              </h1>
              <p className="mt-5 max-w-3xl text-lg leading-8 text-slate-300">
                {tournament.description ||
                  "Yon konkou konesans kote vitès, presizyon, ak preparasyon fè diferans lan."}
              </p>

              <div className="mt-8 grid gap-4 sm:grid-cols-3">
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <CalendarClock className="h-6 w-6 text-violet-300" />
                  <p className="mt-3 text-sm text-slate-400">Kòmanse</p>
                  <p className="font-black text-white">
                    {tournament.dateLabel} • {tournament.timeLabel}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <Users className="h-6 w-6 text-violet-300" />
                  <p className="mt-3 text-sm text-slate-400">Patisipan</p>
                  <p className="font-black text-white">
                    {tournament.participantCount} / {tournament.maxParticipants}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <Trophy className="h-6 w-6 text-gold" />
                  <p className="mt-3 text-sm text-slate-400">Frè antre</p>
                  <p className="font-black text-white">{tournament.entryFeeLabel}</p>
                </div>
              </div>
            </div>
          </Card>
        </div>

        <aside className="space-y-5 lg:sticky lg:top-24">
          <Card className="p-6">
            <Badge variant="gold">{tournament.startsLabel || "Pare pou defi a"}</Badge>
            <h2 className="mt-4 text-2xl font-black text-white">Antre nan konkou a</h2>
            <p className="mt-2 text-sm leading-6 text-slate-400">
              Peye aksè a, kenbe kòd ou, epi retounen lè match la ouvè.
            </p>
            <Button asChild className="mt-5 w-full" size="lg">
              <a href={tournament.registerUrl}>
                Enskri kounye a <ArrowRight className="h-5 w-5" />
              </a>
            </Button>
            <div className="mt-5 h-2 overflow-hidden rounded-full bg-white/10">
              <div
                className="h-full rounded-full bg-gradient-to-r from-violet-500 to-gold"
                style={{ width: `${progress}%` }}
              />
            </div>
            <p className="mt-2 text-xs text-slate-400">{progress}% kapasite ranpli</p>
          </Card>

          <Card className="p-6">
            <div className="flex items-center gap-3">
              <Medal className="h-7 w-7 text-gold" />
              <h2 className="text-2xl font-black text-white">Prim yo</h2>
            </div>
            <div className="mt-5 space-y-3">
              {tournament.prizes.map((prize) => (
                <div
                  className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3"
                  key={prize.rank}
                >
                  <span className="font-black text-white">#{prize.rank}</span>
                  <span className="font-black text-gold">{prize.label}</span>
                </div>
              ))}
            </div>
          </Card>

          <Card className="p-6">
            <div className="flex items-center gap-3">
              <ShieldCheck className="h-7 w-7 text-emerald-300" />
              <h2 className="text-2xl font-black text-white">Règ serye</h2>
            </div>
            <div className="mt-5 space-y-3 text-sm text-slate-300">
              {[
                "Yon sèl aksè pou chak jwè.",
                "Peman valide avan jwèt la.",
                "Classement otomatik selon pwen ak tan.",
                "Tout aktivite sispèk ka verifye.",
              ].map((item) => (
                <p className="flex gap-2" key={item}>
                  <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-300" />
                  {item}
                </p>
              ))}
            </div>
          </Card>
        </aside>
      </section>

      {tournament.sponsors.length ? (
        <section className="container pb-14">
          <div className="mb-5">
            <p className="text-sm font-black text-violet-300">Patnè</p>
            <h2 className="mt-2 text-3xl font-black text-white">Sponsors tounwa sa a</h2>
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {tournament.sponsors.map((sponsor) => (
              <Card className="p-5" key={sponsor.id}>
                <p className="text-lg font-black text-white">{sponsor.name}</p>
                <p className="mt-1 text-sm text-slate-400">{sponsor.tierLabel}</p>
                {sponsor.website ? (
                  <Button asChild className="mt-4" size="sm" variant="ghost">
                    <a href={sponsor.website}>Vizite</a>
                  </Button>
                ) : null}
              </Card>
            ))}
          </div>
        </section>
      ) : null}
    </main>
  );
}
