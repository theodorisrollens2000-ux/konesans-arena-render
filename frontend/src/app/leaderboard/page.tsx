import { ArrowRight, Medal, Trophy, Users, WalletCards } from "lucide-react";
import Link from "next/link";

import { Navbar } from "@/components/navbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getLeaderboard } from "@/lib/api";
import { fallbackHome } from "@/lib/fallback-home";
import type { LeaderboardPlayer } from "@/lib/types";
import { cn } from "@/lib/utils";

export const dynamic = "force-dynamic";

function playerHref(name: string) {
  return `/players/${encodeURIComponent(name)}`;
}

function PodiumCard({ player }: { player: LeaderboardPlayer }) {
  return (
    <Card
      className={cn(
        "p-5 text-center transition hover:-translate-y-1 hover:border-violet-400/50",
        player.rank === 1 && "border-gold/40 bg-gold/10",
      )}
    >
      <div
        className={cn(
          "mx-auto grid h-14 w-14 place-items-center rounded-2xl text-lg font-black",
          player.rank === 1 ? "bg-gold text-slate-950" : "bg-violet-500/20 text-violet-100",
        )}
      >
        #{player.rank}
      </div>
      <h2 className="mt-4 text-2xl font-black text-white">{player.name}</h2>
      <p className="mt-2 text-sm text-slate-400">{player.gamesPlayed} jwèt</p>
      <p className="mt-4 text-4xl font-black text-gold">{player.bestScore}</p>
      <p className="text-xs font-bold uppercase tracking-[0.16em] text-slate-500">pwen</p>
      <Button asChild className="mt-5 w-full" variant="ghost">
        <Link href={playerHref(player.name)}>
          Wè profil <ArrowRight className="h-4 w-4" />
        </Link>
      </Button>
    </Card>
  );
}

export default async function LeaderboardPage() {
  const payload = await getLeaderboard().catch(() => ({ results: fallbackHome.leaderboard }));
  const players = payload.results;
  const podium = players.slice(0, 3);
  const rest = players.slice(3);

  return (
    <main className="arena-shell min-h-screen text-white">
      <Navbar />
      <section className="container py-12 sm:py-16">
        <Badge variant="gold">Classement</Badge>
        <div className="mt-5 grid gap-8 lg:grid-cols-[1fr_0.38fr] lg:items-end">
          <div>
            <h1 className="max-w-3xl text-5xl font-black leading-tight sm:text-6xl">
              Pi bon jwè yo sou Konesans Arena.
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300">
              Classement la baze sou pwen, match fini, ak pèfòmans reyèl.
            </p>
          </div>
          <Card className="grid grid-cols-3 gap-3 p-4 text-center">
            <div>
              <Trophy className="mx-auto h-6 w-6 text-gold" />
              <p className="mt-2 text-2xl font-black">{players.length}</p>
              <p className="text-xs text-slate-400">Jwè</p>
            </div>
            <div>
              <Medal className="mx-auto h-6 w-6 text-violet-300" />
              <p className="mt-2 text-2xl font-black">{players[0]?.bestScore ?? 0}</p>
              <p className="text-xs text-slate-400">Top score</p>
            </div>
            <div>
              <Users className="mx-auto h-6 w-6 text-emerald-300" />
              <p className="mt-2 text-2xl font-black">
                {players.reduce((sum, player) => sum + player.gamesPlayed, 0)}
              </p>
              <p className="text-xs text-slate-400">Jwèt</p>
            </div>
          </Card>
        </div>
      </section>

      <section className="container pb-14">
        <div className="grid gap-5 md:grid-cols-3">
          {podium.map((player) => (
            <PodiumCard key={player.name} player={player} />
          ))}
        </div>

        <Card className="mt-6 overflow-hidden p-4">
          <div className="mb-4 flex items-center gap-3 px-2">
            <WalletCards className="h-6 w-6 text-violet-300" />
            <h2 className="text-2xl font-black text-white">Tout classement</h2>
          </div>
          <div className="space-y-2">
            {rest.map((player) => (
              <Link
                className="grid gap-3 rounded-2xl border border-white/10 bg-white/[0.04] px-4 py-3 transition hover:border-violet-400/50 hover:bg-violet-500/10 sm:grid-cols-[auto_1fr_auto]"
                href={playerHref(player.name)}
                key={player.name}
              >
                <span className="grid h-9 w-9 place-items-center rounded-full bg-white/10 text-sm font-black text-slate-200">
                  #{player.rank}
                </span>
                <span>
                  <span className="block font-black text-white">{player.name}</span>
                  <span className="text-sm text-slate-400">{player.gamesPlayed} jwèt</span>
                </span>
                <span className="font-black text-gold">{player.bestScore} pwen</span>
              </Link>
            ))}
            {!rest.length ? (
              <p className="px-2 py-6 text-center text-sm text-slate-400">
                Plis rezilta ap parèt apre lòt match yo.
              </p>
            ) : null}
          </div>
        </Card>
      </section>
    </main>
  );
}
