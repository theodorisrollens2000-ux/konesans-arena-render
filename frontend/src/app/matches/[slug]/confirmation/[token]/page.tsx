"use client";

import { ArrowRight, CheckCircle2, Clock, Loader2, ShieldCheck, Trophy } from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getPlayerMatch } from "@/lib/api";
import { participantStatusVariant } from "@/lib/format";
import type { PlayerMatchPayload } from "@/lib/types";

export default function MatchConfirmationPage() {
  const params = useParams<{ slug: string; token: string }>();
  const [data, setData] = useState<PlayerMatchPayload | null>(null);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getPlayerMatch(params.slug, params.token)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Nou pa jwenn enskripsyon an."))
      .finally(() => setLoading(false));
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
          <p className="text-xl font-black text-white">Enskripsyon an pa disponib.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Button asChild className="mt-5" variant="ghost">
            <Link href={`/matches/${params.slug}`}>Retounen sou match la</Link>
          </Button>
        </Card>
      </main>
    );
  }

  const { match, participant, state } = data;
  const canPlay = state.canPlay;

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-4xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href={`/matches/${match.slug}`}>Match la</Link>
          </Button>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[1fr_0.8fr]">
          <Card className="p-6 sm:p-8">
            <div className="flex items-center gap-3">
              <CheckCircle2 className="h-9 w-9 text-emerald-300" />
              <div>
                <p className="text-sm font-black text-violet-300">Konfimasyon</p>
                <h1 className="text-3xl font-black text-white sm:text-5xl">
                  Plas ou anrejistre
                </h1>
              </div>
            </div>

            <div className="mt-6 rounded-3xl border border-white/10 bg-white/[0.045] p-5">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm text-slate-400">Jwè</p>
                  <p className="text-2xl font-black text-white">{participant.playerName}</p>
                </div>
                <Badge variant={participantStatusVariant(participant.status)}>
                  {participant.statusLabel}
                </Badge>
              </div>
              <div className="mt-5 grid gap-3 text-sm text-slate-300 sm:grid-cols-3">
                <span>{match.entryFeeLabel}</span>
                <span>{match.totalQuestions} kesyon</span>
                <span>{match.timePerQuestion}s/kesyon</span>
              </div>
            </div>

            <p className="mt-5 leading-7 text-slate-300">
              {participant.status === "approved"
                ? "Aksè ou valide. Lè match la lanse, ou kapab antre epi jwe sou Next."
                : "Demann nan resevwa. Òganizatè a ap valide aksè/peman an avan match la lanse."}
            </p>

            <div className="mt-6 flex flex-col gap-3 sm:flex-row">
              {canPlay ? (
                <Button asChild size="lg">
                  <Link href={state.playUrl}>
                    Jwe kounye a <ArrowRight className="h-5 w-5" />
                  </Link>
                </Button>
              ) : (
                <Button asChild size="lg" variant="ghost">
                  <Link href={`/matches/${match.slug}`}>
                    Tcheke match la <ArrowRight className="h-5 w-5" />
                  </Link>
                </Button>
              )}
              {participant.score !== null ? (
                <Button asChild size="lg" variant="gold">
                  <Link href={state.resultUrl}>Wè rezilta mwen</Link>
                </Button>
              ) : null}
            </div>
          </Card>

          <div className="space-y-4">
            <Card className="p-5">
              <Clock className="h-7 w-7 text-gold" />
              <p className="mt-4 text-sm font-black text-violet-300">Match</p>
              <h2 className="mt-1 text-2xl font-black text-white">{match.title}</h2>
              <p className="mt-3 text-sm leading-6 text-slate-400">
                Score a baze sou bon repons ak vitès ou. Pi vit ou reponn byen, pi gwo pwen ou ka pran.
              </p>
            </Card>
            <Card className="p-5">
              <ShieldCheck className="h-7 w-7 text-emerald-300" />
              <p className="mt-4 text-sm font-black text-violet-300">Transparans</p>
              <p className="mt-2 text-sm leading-6 text-slate-400">
                Classement lan klase sou pwen, apre sa sou tan jwè a pran pou fini.
              </p>
            </Card>
            <Card className="p-5">
              <Trophy className="h-7 w-7 text-gold" />
              <p className="mt-4 text-sm font-black text-violet-300">Pool prim</p>
              <p className="mt-1 text-2xl font-black text-white">
                {match.prizes.totalPrizePoolLabel}
              </p>
            </Card>
          </div>
        </section>
      </div>
    </main>
  );
}
