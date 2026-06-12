"use client";

import {
  CalendarClock,
  CheckCircle2,
  Gamepad2,
  Loader2,
  LockKeyhole,
  Medal,
  ShieldCheck,
  Trophy,
  Users,
} from "lucide-react";
import Link from "next/link";
import { useParams } from "next/navigation";
import type { FormEvent } from "react";
import { useEffect, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getPublicMatch, joinPublicMatch } from "@/lib/api";
import { formatShortDate, matchStatusVariant } from "@/lib/format";
import type { PublicMatchPayload } from "@/lib/types";

function inputClass() {
  return "h-14 w-full rounded-2xl border border-white/10 bg-white/[0.055] px-4 py-3 text-white outline-none transition placeholder:text-slate-500 focus:border-violet-400/70";
}

export default function PublicMatchPage() {
  const params = useParams<{ slug: string }>();
  const slug = params.slug;
  const [data, setData] = useState<PublicMatchPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [playing, setPlaying] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    getPublicMatch(slug)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Match la pa disponib."))
      .finally(() => setLoading(false));
  }, [slug]);

  async function onRegister(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setSubmitting(true);
    setError("");
    setSuccess("");

    try {
      const result = await joinPublicMatch(slug, {
        action: "register",
        playerName: String(form.get("playerName") ?? ""),
        email: String(form.get("email") ?? ""),
        phone: String(form.get("phone") ?? ""),
        accessCode: String(form.get("accessCode") ?? ""),
      });
      if (result.confirmationUrl) {
        window.location.href = result.confirmationUrl;
        return;
      }
      setData(result);
      setSuccess(result.message ?? "Demann ou ale. Òganizatè a ap valide aksè a.");
      event.currentTarget.reset();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Enskripsyon an pa pase.");
    } finally {
      setSubmitting(false);
    }
  }

  async function onPlay(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setPlaying(true);
    setError("");

    try {
      const result = await joinPublicMatch(slug, {
        action: "play",
        playerName: String(form.get("playName") ?? ""),
      });
      if (result.redirectUrl) {
        window.location.href = result.redirectUrl;
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Ou poko kapab jwe.");
      setPlaying(false);
    }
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
          <p className="font-black text-white">Nou pa jwenn match sa a.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Button asChild className="mt-5" variant="ghost">
            <Link href="/">Retounen akèy</Link>
          </Button>
        </Card>
      </main>
    );
  }

  const { match } = data;

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-6xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href="/">Akèy</Link>
          </Button>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[1fr_0.42fr]">
          <Card className="overflow-hidden">
            <div className="relative min-h-64 border-b border-white/10 bg-[radial-gradient(circle_at_50%_0%,rgba(249,200,70,0.22),transparent_36%),linear-gradient(135deg,rgba(124,58,237,0.42),rgba(5,6,20,0.95))] p-6 sm:p-8">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant={matchStatusVariant(match.status)}>{match.statusLabel}</Badge>
                {match.isTraining ? (
                  <Badge variant="success">Gratis</Badge>
                ) : (
                  <Badge variant="gold">{match.entryFeeLabel}</Badge>
                )}
              </div>
              <h1 className="mt-6 max-w-3xl text-4xl font-black text-white sm:text-6xl">
                {match.title}
              </h1>
              <p className="mt-4 max-w-2xl leading-7 text-slate-300">
                {match.description || "Defye lòt jwè yo, fè pi bon score, epi pran plas ou nan classement lan."}
              </p>
              <div className="mt-6 flex flex-wrap gap-3 text-sm text-slate-300">
                <span>Òganizatè: {match.organizer.username}</span>
                <span>•</span>
                <span>{match.totalQuestions} kesyon</span>
                <span>•</span>
                <span>{match.timePerQuestion}s/kesyon</span>
              </div>
            </div>

            <div className="grid gap-4 p-5 sm:grid-cols-2 lg:grid-cols-4">
              <Card className="p-4">
                <Users className="h-6 w-6 text-violet-300" />
                <p className="mt-3 text-2xl font-black text-white">
                  {match.approvedCount}/{match.maxParticipants}
                </p>
                <p className="text-xs text-slate-400">Patisipan</p>
              </Card>
              <Card className="p-4">
                <CalendarClock className="h-6 w-6 text-gold" />
                <p className="mt-3 text-base font-black text-white">
                  {formatShortDate(match.scheduledAt, true)}
                </p>
                <p className="text-xs text-slate-400">Kòmanse</p>
              </Card>
              <Card className="p-4">
                <Trophy className="h-6 w-6 text-gold" />
                <p className="mt-3 text-2xl font-black text-white">
                  {match.prizes.totalPrizePoolLabel}
                </p>
                <p className="text-xs text-slate-400">Pool prim</p>
              </Card>
              <Card className="p-4">
                <ShieldCheck className="h-6 w-6 text-emerald-300" />
                <p className="mt-3 text-2xl font-black text-white">Fair play</p>
                <p className="text-xs text-slate-400">Classement verifye</p>
              </Card>
            </div>
          </Card>

          <aside className="space-y-5">
            <Card className="p-5">
              <p className="text-sm font-black text-violet-300">Prim yo</p>
              <div className="mt-4 space-y-3">
                {match.prizes.distribution.map((prize) => (
                  <div
                    className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3"
                    key={prize.rank}
                  >
                    <span className="flex items-center gap-2 font-black text-white">
                      <Medal className="h-4 w-4 text-gold" />
                      #{prize.rank}
                    </span>
                    <span className="font-black text-gold">{prize.label}</span>
                  </div>
                ))}
              </div>
              <p className="mt-4 text-xs leading-5 text-slate-400">
                Prim yo suiv classement final la.
              </p>
            </Card>

            <Card className="p-5">
              <p className="text-sm font-black text-violet-300">Aksè jwè</p>
              <form className="mt-4 space-y-3" onSubmit={onPlay}>
                <input
                  className={inputClass()}
                  name="playName"
                  placeholder="Non enskripsyon an"
                  required
                />
                <Button className="w-full" disabled={playing} type="submit">
                  {playing ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Gamepad2 className="h-4 w-4" />
                  )}
                  Jwe / rezilta
                </Button>
              </form>
            </Card>
          </aside>
        </section>

        <section className="grid gap-6 pb-12 lg:grid-cols-[0.55fr_0.45fr]">
          <Card className="p-6 sm:p-8">
            <div className="mb-6 flex items-center gap-3">
              <CheckCircle2 className="h-8 w-8 text-emerald-300" />
              <div>
                <p className="text-sm font-black text-violet-300">
                  Enskripsyon
                </p>
                <h2 className="text-3xl font-black text-white">
                  Rezève plas ou
                </h2>
              </div>
            </div>

            {error ? (
              <div className="mb-5 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                {error}
              </div>
            ) : null}
            {success ? (
              <div className="mb-5 rounded-2xl border border-emerald-400/25 bg-emerald-500/10 px-4 py-3 text-sm font-bold text-emerald-100">
                {success}
              </div>
            ) : null}

            {data.canRegister ? (
              <form className="grid gap-4 md:grid-cols-2" onSubmit={onRegister}>
                <label className="block md:col-span-2">
                  <span className="mb-2 block text-sm font-bold text-slate-300">
                    Non w
                  </span>
                  <input
                    className={inputClass()}
                    name="playerName"
                    placeholder="Eg. Jean"
                    required
                  />
                </label>
                <label className="block">
                  <span className="mb-2 block text-sm font-bold text-slate-300">
                    Telefòn
                  </span>
                  <input
                    className={inputClass()}
                    name="phone"
                    placeholder="+509..."
                  />
                </label>
                <label className="block">
                  <span className="mb-2 block text-sm font-bold text-slate-300">
                    Imèl
                  </span>
                  <input
                    className={inputClass()}
                    name="email"
                    placeholder="ou@email.com"
                    type="email"
                  />
                </label>
                {match.hasAccessCode ? (
                  <label className="block md:col-span-2">
                    <span className="mb-2 flex items-center gap-2 text-sm font-bold text-slate-300">
                      <LockKeyhole className="h-4 w-4 text-gold" />
                      Kòd aksè
                    </span>
                    <input
                      className={inputClass()}
                      name="accessCode"
                      placeholder="Antre kòd òganizatè a..."
                      required
                    />
                  </label>
                ) : null}
                <Button
                  className="md:col-span-2"
                  data-testid="public-register-submit"
                  disabled={submitting}
                  size="lg"
                  type="submit"
                >
                  {submitting ? (
                    <Loader2 className="h-5 w-5 animate-spin" />
                  ) : (
                    <CheckCircle2 className="h-5 w-5" />
                  )}
                  Enskri kounye a
                </Button>
              </form>
            ) : (
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-5 text-slate-300">
                  Enskripsyon poko ouvè.
              </div>
            )}
          </Card>

          <Card className="p-6 sm:p-8">
            <p className="text-sm font-black text-violet-300">Règleman</p>
            <h2 className="mt-2 text-3xl font-black text-white">
              Règ match la
            </h2>
            <div className="mt-5 space-y-3 text-sm leading-6 text-slate-300">
              <p>Pi gwo score la genyen. Si egalite, pi bon tan an pase devan.</p>
              {match.rules ? <p>{match.rules}</p> : null}
              {match.ageLimit ? <p>Limit laj: {match.ageLimit} ane +.</p> : null}
            </div>
          </Card>
        </section>
      </div>
    </main>
  );
}
