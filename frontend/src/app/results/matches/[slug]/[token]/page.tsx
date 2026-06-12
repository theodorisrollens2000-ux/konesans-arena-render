"use client";

import { ArrowRight, Clock3, Loader2, Medal, RefreshCw, Trophy, WalletCards } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getPlayerMatchResult } from "@/lib/api";
import { formatShortDate } from "@/lib/format";
import type { PlayerMatchResultPayload } from "@/lib/types";

export default function PlayerMatchResultPage() {
  const params = useParams<{ slug: string; token: string }>();
  const [data, setData] = useState<PlayerMatchResultPayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  async function load() {
    setError("");
    try {
      const payload = await getPlayerMatchResult(params.slug, params.token);
      setData(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Rezilta a pa disponib.");
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params.slug, params.token]);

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
          <p className="text-xl font-black text-white">Rezilta a pa disponib.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Button asChild className="mt-5" variant="ghost">
            <Link href={`/matches/${params.slug}`}>Retounen sou match la</Link>
          </Button>
        </Card>
      </main>
    );
  }

  const { match, participant, ranking, champion } = data;

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-6xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href={`/matches/${match.slug}`}>Match la</Link>
          </Button>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[0.9fr_1.1fr]">
          <Card className="p-6 text-center sm:p-8">
            <Trophy className="mx-auto h-16 w-16 text-gold" />
            <p className="mt-5 text-sm font-black text-violet-300">Rezilta mwen</p>
            <h1 className="mt-2 text-4xl font-black text-white sm:text-6xl">
              {participant.score ?? 0} pwen
            </h1>
            <p className="mt-3 text-slate-400">
              {participant.playerName} • {participant.timeFormatted}
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-2">
              <div className="rounded-3xl border border-white/10 bg-white/[0.045] p-4">
                <Medal className="mx-auto h-6 w-6 text-gold" />
                <p className="mt-2 text-2xl font-black text-white">
                  {participant.position ? `#${participant.position}` : "—"}
                </p>
                <p className="text-xs text-slate-400">Pozisyon</p>
              </div>
              <div className="rounded-3xl border border-white/10 bg-white/[0.045] p-4">
                <WalletCards className="mx-auto h-6 w-6 text-emerald-300" />
                <p className="mt-2 text-2xl font-black text-white">
                  {participant.prizeWon > 0 ? participant.prizeWonLabel : "0 G"}
                </p>
                <p className="text-xs text-slate-400">Prim</p>
              </div>
            </div>

            <div className="mt-6 rounded-3xl border border-white/10 bg-white/[0.035] p-4 text-left">
              <div className="flex items-start gap-3">
                <Clock3 className="mt-1 h-5 w-5 shrink-0 text-gold" />
                <div>
                  <p className="font-black text-white">
                    {data.resultsReleased ? "Classement final" : "Classement ap vini"}
                  </p>
                  <p className="mt-1 text-sm leading-6 text-slate-400">{data.message}</p>
                  {!data.resultsReleased ? (
                    <p className="mt-2 text-sm font-bold text-violet-200">
                      Lè rezilta: {formatShortDate(data.finalAt, true)}
                    </p>
                  ) : null}
                </div>
              </div>
            </div>

            <Button className="mt-6" variant="ghost" onClick={() => void load()}>
              <RefreshCw className="h-4 w-4" />
              Rafrechi
            </Button>
          </Card>

          <div className="space-y-5">
            <Card className="p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-black text-violet-300">Match</p>
                  <h2 className="mt-1 text-3xl font-black text-white">{match.title}</h2>
                </div>
                <Badge variant={data.resultsReleased ? "success" : "gold"}>
                  {data.resultsReleased ? "Pibliye" : "Ap tann"}
                </Badge>
              </div>
              <div className="mt-5 grid gap-3 sm:grid-cols-3">
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <p className="text-xs text-slate-400">Pool prim</p>
                  <p className="mt-1 font-black text-white">{match.prizes.totalPrizePoolLabel}</p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <p className="text-xs text-slate-400">Patisipan</p>
                  <p className="mt-1 font-black text-white">
                    {match.approvedCount}/{match.maxParticipants}
                  </p>
                </div>
                <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                  <p className="text-xs text-slate-400">Champion</p>
                  <p className="mt-1 truncate font-black text-white">
                    {champion?.playerName ?? "—"}
                  </p>
                </div>
              </div>
            </Card>

            <Card className="p-6">
              <div className="flex items-center justify-between gap-3">
                <p className="text-sm font-black text-violet-300">Top jwè yo</p>
                <Badge variant="muted">{ranking.length} rezilta</Badge>
              </div>
              <div className="mt-5 space-y-3">
                {ranking.length ? (
                  ranking.map((player) => (
                    <div
                      className="flex items-center justify-between gap-3 rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3"
                      key={player.id}
                    >
                      <div className="flex min-w-0 items-center gap-3">
                        <span className="grid h-9 w-9 shrink-0 place-items-center rounded-full bg-violet-500/20 text-sm font-black text-violet-100">
                          #{player.position ?? "—"}
                        </span>
                        <div className="min-w-0">
                          <p className="truncate font-black text-white">{player.playerName}</p>
                          <p className="text-xs text-slate-500">{player.timeFormatted}</p>
                        </div>
                      </div>
                      <div className="text-right">
                        <p className="font-black text-white">{player.score ?? 0} pwen</p>
                        {player.prizeWon > 0 ? (
                          <p className="text-xs font-black text-gold">{player.prizeWonLabel}</p>
                        ) : null}
                      </div>
                    </div>
                  ))
                ) : (
                  <p className="rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-sm text-slate-400">
                    Pa gen rezilta pibliye ankò.
                  </p>
                )}
              </div>
            </Card>

            <Button asChild variant="link">
              <Link href={`/matches/${match.slug}`}>
                Retounen sou match la <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </div>
        </section>
      </div>
    </main>
  );
}
