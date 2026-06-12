"use client";

import {
  ArrowLeft,
  CalendarClock,
  Check,
  Clipboard,
  Download,
  ExternalLink,
  Loader2,
  Play,
  ShieldCheck,
  Trophy,
  Upload,
  Users,
  X,
} from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  getManagedMatch,
  launchManagedMatch,
  updateMatchParticipant,
} from "@/lib/auth";
import { formatShortDate, matchStatusVariant, participantStatusVariant } from "@/lib/format";
import type { ManagedMatchPayload, MatchParticipant } from "@/lib/types";
import { cn } from "@/lib/utils";

function ParticipantRow({
  participant,
  onAction,
  busy,
  locked,
}: {
  participant: MatchParticipant;
  onAction: (participantId: number, action: "approve" | "reject") => void;
  busy: boolean;
  locked: boolean;
}) {
  return (
    <div
      className={cn(
        "grid gap-4 rounded-2xl border border-white/10 bg-white/[0.045] p-4 md:grid-cols-[1fr_auto]",
        participant.status === "rejected" && "opacity-60",
      )}
    >
      <div>
        <div className="flex flex-wrap items-center gap-2">
          <p className="font-black text-white">{participant.playerName}</p>
          <Badge variant={participantStatusVariant(participant.status)}>
            {participant.statusLabel}
          </Badge>
          {participant.score !== null ? (
            <Badge variant="default">
              {participant.score} pwen
            </Badge>
          ) : null}
          {participant.position ? (
            <Badge variant="gold">#{participant.position}</Badge>
          ) : null}
          {participant.prizeWon > 0 ? (
            <Badge variant="success">{participant.prizeWonLabel}</Badge>
          ) : null}
        </div>
        <div className="mt-2 flex flex-wrap gap-3 text-xs text-slate-400">
          {participant.email ? <span>{participant.email}</span> : null}
          {participant.phone ? <span>{participant.phone}</span> : null}
          <span>{formatShortDate(participant.registeredAt)}</span>
          <a className="text-violet-300 hover:text-white" href={participant.playUrl}>
            Link jwe
          </a>
        </div>
      </div>

      {participant.status === "pending" && !locked ? (
        <div className="flex gap-2 md:justify-end">
          <Button
            data-testid="participant-approve"
            disabled={busy}
            size="sm"
            type="button"
            onClick={() => onAction(participant.id, "approve")}
          >
            <Check className="h-4 w-4" />
            Apwouve
          </Button>
          <Button
            disabled={busy}
            size="sm"
            type="button"
            variant="ghost"
            onClick={() => onAction(participant.id, "reject")}
          >
            <X className="h-4 w-4" />
            Refize
          </Button>
        </div>
      ) : null}
    </div>
  );
}

export default function ManagedMatchPage() {
  const params = useParams<{ slug: string }>();
  const router = useRouter();
  const slug = params.slug;
  const [data, setData] = useState<ManagedMatchPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [launching, setLaunching] = useState(false);
  const [copied, setCopied] = useState(false);
  const [error, setError] = useState("");

  useEffect(() => {
    getManagedMatch(slug)
      .then(setData)
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Ou bezwen konekte.");
        router.replace(`/login?next=/app/matches/${slug}`);
      })
      .finally(() => setLoading(false));
  }, [router, slug]);

  const publicJoinUrl = useMemo(() => {
    if (typeof window === "undefined") return `/matches/${slug}`;
    return `${window.location.origin}/matches/${slug}`;
  }, [slug]);

  async function copyJoinUrl() {
    await navigator.clipboard.writeText(publicJoinUrl);
    setCopied(true);
    window.setTimeout(() => setCopied(false), 1800);
  }

  async function onParticipantAction(
    participantId: number,
    action: "approve" | "reject",
  ) {
    setBusyId(participantId);
    setError("");
    try {
      const result = await updateMatchParticipant(slug, participantId, action);
      setData((current) => {
        if (!current) return current;
        return {
          ...current,
          participants: current.participants.map((participant) =>
            participant.id === participantId ? result.participant : participant,
          ),
        };
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Aksyon an pa pase.");
    } finally {
      setBusyId(null);
    }
  }

  async function onLaunch() {
    setLaunching(true);
    setError("");
    try {
      setData(await launchManagedMatch(slug));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Match la pa lanse.");
    } finally {
      setLaunching(false);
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
          <p className="font-black text-white">Pa ka chaje match la.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
        </Card>
      </main>
    );
  }

  const { match, participants } = data;
  const canLaunch = match.status === "pending" || match.status === "ready";
  const lockedParticipants = !canLaunch;

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-7xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href="/app">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[1fr_0.42fr]">
          <Card className="p-6 sm:p-8">
            <div className="flex flex-col gap-5 md:flex-row md:items-start md:justify-between">
              <div>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge variant={matchStatusVariant(match.status)}>
                    {match.statusLabel}
                  </Badge>
                  {match.isTraining ? <Badge variant="success">Gratis</Badge> : null}
                  {match.accessCode ? <Badge variant="muted">Kòd aksè</Badge> : null}
                </div>
                <h1 className="mt-4 max-w-3xl text-4xl font-black text-white sm:text-5xl">
                  {match.title}
                </h1>
                <p className="mt-4 max-w-3xl leading-7 text-slate-400">
                  {match.description || "Konkou a pare pou resevwa patisipan yo."}
                </p>
              </div>
              <Trophy className="h-14 w-14 shrink-0 text-gold" />
            </div>

            {error ? (
              <div className="mt-6 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                {error}
              </div>
            ) : null}

            <div className="mt-8 grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
              <Card className="p-4">
                <Users className="h-6 w-6 text-violet-300" />
                <p className="mt-3 text-2xl font-black text-white">
                  {match.approvedCount}/{match.maxParticipants}
                </p>
                <p className="text-xs text-slate-400">Patisipan apwouve</p>
              </Card>
              <Card className="p-4">
                <ShieldCheck className="h-6 w-6 text-emerald-300" />
                <p className="mt-3 text-2xl font-black text-white">
                  {match.pendingCount}
                </p>
                <p className="text-xs text-slate-400">Ap tann validasyon</p>
              </Card>
              <Card className="p-4">
                <CalendarClock className="h-6 w-6 text-gold" />
                <p className="mt-3 text-lg font-black text-white">
                  {formatShortDate(match.scheduledAt)}
                </p>
                <p className="text-xs text-slate-400">Lè match la</p>
              </Card>
              <Card className="p-4">
                <Trophy className="h-6 w-6 text-gold" />
                <p className="mt-3 text-2xl font-black text-white">
                  {match.prizes.totalPrizePoolLabel}
                </p>
                <p className="text-xs text-slate-400">Pool prim</p>
              </Card>
            </div>

            <div className="mt-8 rounded-3xl border border-violet-400/20 bg-violet-500/10 p-4">
              <p className="text-sm font-black text-violet-200">
                Link pou patisipan yo
              </p>
              <div className="mt-3 grid gap-3 lg:grid-cols-[1fr_auto_auto]">
                <input
                  className="h-12 rounded-2xl border border-white/10 bg-black/20 px-4 text-sm text-slate-200 outline-none"
                  readOnly
                  value={publicJoinUrl}
                />
                <Button type="button" variant="ghost" onClick={copyJoinUrl}>
                  <Clipboard className="h-4 w-4" />
                  {copied ? "Kopye" : "Kopye"}
                </Button>
                <Button asChild variant="gold">
                  <Link href={`/matches/${slug}`}>
                    Louvri <ExternalLink className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </div>
          </Card>

          <aside className="space-y-5">
            <Card className="p-5">
              <p className="text-sm font-black text-violet-300">Aksyon rapid</p>
              <div className="mt-4 space-y-3">
                <Button
                  className="w-full"
                  data-testid="launch-match"
                  disabled={!canLaunch || launching}
                  type="button"
                  onClick={onLaunch}
                >
                  {launching ? (
                    <Loader2 className="h-4 w-4 animate-spin" />
                  ) : (
                    <Play className="h-4 w-4" />
                  )}
                  Lanse match la
                </Button>
                <Button asChild className="w-full" variant="ghost">
                  <a href={data.actions.importUrl}>
                    <Upload className="h-4 w-4" />
                    Import Excel
                  </a>
                </Button>
                <Button asChild className="w-full" variant="ghost">
                  <a href={data.actions.exportUrl}>
                    <Download className="h-4 w-4" />
                    Export CSV
                  </a>
                </Button>
              </div>
            </Card>

            <Card className="p-5">
              <p className="text-sm font-black text-violet-300">Distribisyon</p>
              <div className="mt-4 space-y-3">
                {match.prizes.distribution.map((prize) => (
                  <div
                    className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.045] px-4 py-3"
                    key={prize.rank}
                  >
                    <span className="font-black text-white">
                      #{prize.rank} · {prize.percent}%
                    </span>
                    <span className="font-black text-gold">{prize.label}</span>
                  </div>
                ))}
                <div className="flex items-center justify-between px-1 text-sm text-slate-400">
                  <span>Frais platfòm</span>
                  <span>{match.platformFeePct}% · {match.prizes.platformFeeLabel}</span>
                </div>
              </div>
            </Card>
          </aside>
        </section>

        <section className="pb-12">
          <div className="mb-5 flex items-end justify-between gap-4">
            <div>
              <p className="text-sm font-black text-violet-300">Patisipan yo</p>
              <h2 className="mt-2 text-3xl font-black text-white">
                Validasyon ak suivi
              </h2>
            </div>
            <Badge variant="muted">{participants.length} total</Badge>
          </div>

          {participants.length ? (
            <div className="space-y-3">
              {participants.map((participant) => (
                <ParticipantRow
                  busy={busyId === participant.id}
                  key={participant.id}
                  locked={lockedParticipants}
                  participant={participant}
                  onAction={onParticipantAction}
                />
              ))}
            </div>
          ) : (
            <Card className="p-8 text-center">
              <Users className="mx-auto h-12 w-12 text-violet-300" />
              <p className="mt-4 text-xl font-black text-white">
                Pokenn patisipan ankò
              </p>
              <p className="mt-2 text-sm text-slate-400">
                Voye link piblik la bay jwè yo pou yo enskri.
              </p>
            </Card>
          )}
        </section>
      </div>
    </main>
  );
}
