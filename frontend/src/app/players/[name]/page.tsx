import { ArrowLeft, CalendarClock, Medal, Trophy, UserCircle, WalletCards } from "lucide-react";
import Link from "next/link";
import { notFound } from "next/navigation";

import { Navbar } from "@/components/navbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getPlayerProfile } from "@/lib/api";
import { fallbackHome } from "@/lib/fallback-home";
import { formatShortDate } from "@/lib/format";
import type { PlayerProfilePayload } from "@/lib/types";

export const dynamic = "force-dynamic";

function fallbackProfile(name: string): PlayerProfilePayload | null {
  const player = fallbackHome.leaderboard.find((item) => item.name === name);
  if (!player) return null;
  const now = new Date().toISOString();
  return {
    name: player.name,
    gamesPlayed: player.gamesPlayed,
    totalScore: player.bestScore,
    bestScore: player.bestScore,
    tournamentsPlayed: 0,
    tournamentsWon: player.rank === 1 ? 1 : 0,
    totalEarnings: player.totalEarnings,
    totalEarningsLabel: player.totalEarningsLabel,
    createdAt: now,
    lastActive: now,
    recentQuizzes: [],
    tournaments: [],
    matches: [],
  };
}

async function loadProfile(name: string) {
  try {
    return await getPlayerProfile(name);
  } catch {
    return fallbackProfile(name);
  }
}

export default async function PlayerProfilePage({
  params,
}: {
  params: Promise<{ name: string }>;
}) {
  const { name } = await params;
  const decodedName = decodeURIComponent(name);
  const profile = await loadProfile(decodedName);

  if (!profile) {
    notFound();
  }

  return (
    <main className="arena-shell min-h-screen text-white">
      <Navbar />
      <section className="container py-10">
        <Button asChild size="sm" variant="ghost">
          <Link href="/leaderboard">
            <ArrowLeft className="h-4 w-4" />
            Classement
          </Link>
        </Button>

        <div className="mt-6 grid gap-6 lg:grid-cols-[0.38fr_1fr]">
          <Card className="p-6">
            <UserCircle className="h-16 w-16 text-violet-300" />
            <Badge className="mt-5" variant="gold">Profil jwè</Badge>
            <h1 className="mt-4 text-4xl font-black text-white">{profile.name}</h1>
            <p className="mt-3 text-sm text-slate-400">
              Dènye aktivite: {formatShortDate(profile.lastActive)}
            </p>

            <div className="mt-6 grid grid-cols-2 gap-3">
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Trophy className="h-5 w-5 text-gold" />
                <p className="mt-2 text-2xl font-black">{profile.bestScore}</p>
                <p className="text-xs text-slate-400">Pi bon pwen</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Medal className="h-5 w-5 text-violet-300" />
                <p className="mt-2 text-2xl font-black">{profile.gamesPlayed}</p>
                <p className="text-xs text-slate-400">Jwèt</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <WalletCards className="h-5 w-5 text-emerald-300" />
                <p className="mt-2 text-2xl font-black">{profile.totalEarningsLabel}</p>
                <p className="text-xs text-slate-400">Prim</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <CalendarClock className="h-5 w-5 text-violet-300" />
                <p className="mt-2 text-2xl font-black">{profile.tournamentsWon}</p>
                <p className="text-xs text-slate-400">Viktwa</p>
              </div>
            </div>
          </Card>

          <div className="space-y-6">
            <Card className="p-6">
              <h2 className="text-2xl font-black text-white">Match yo</h2>
              <div className="mt-5 space-y-3">
                {profile.matches.map((match) => (
                  <a
                    className="grid gap-2 rounded-2xl border border-white/10 bg-white/[0.045] p-4 transition hover:border-violet-400/50"
                    href={match.detailUrl}
                    key={match.id}
                  >
                    <span className="font-black text-white">{match.title}</span>
                    <span className="text-sm text-slate-400">
                      {match.score ?? 0} pwen • {match.timeFormatted || "Tan pa disponib"} • {match.prizeWonLabel}
                    </span>
                  </a>
                ))}
                {!profile.matches.length ? (
                  <p className="text-sm text-slate-400">Jwè sa a poko gen match resan.</p>
                ) : null}
              </div>
            </Card>

            <Card className="p-6">
              <h2 className="text-2xl font-black text-white">Tounwa ak quiz</h2>
              <div className="mt-5 grid gap-3 md:grid-cols-2">
                {profile.tournaments.map((tournament) => (
                  <a
                    className="rounded-2xl border border-white/10 bg-white/[0.045] p-4 transition hover:border-violet-400/50"
                    href={tournament.detailUrl}
                    key={tournament.id}
                  >
                    <span className="block font-black text-white">{tournament.title}</span>
                    <span className="mt-1 block text-sm text-slate-400">
                      {tournament.score ?? 0}/{tournament.totalQuestions} • {tournament.statusLabel}
                    </span>
                  </a>
                ))}
                {profile.recentQuizzes.map((quiz) => (
                  <div
                    className="rounded-2xl border border-white/10 bg-white/[0.045] p-4"
                    key={`quiz-${quiz.id}`}
                  >
                    <span className="block font-black text-white">Quiz rapid</span>
                    <span className="mt-1 block text-sm text-slate-400">
                      {quiz.score}/{quiz.totalQuestions} • {formatShortDate(quiz.createdAt)}
                    </span>
                  </div>
                ))}
                {!profile.tournaments.length && !profile.recentQuizzes.length ? (
                  <p className="text-sm text-slate-400">Pa gen lòt aktivite pou kounye a.</p>
                ) : null}
              </div>
            </Card>
          </div>
        </div>
      </section>
    </main>
  );
}
