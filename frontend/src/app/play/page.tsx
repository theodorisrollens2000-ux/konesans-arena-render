"use client";

import {
  ArrowRight,
  CheckCircle2,
  Clock3,
  Gamepad2,
  History,
  Loader2,
  RotateCcw,
  Sparkles,
  Trophy,
  XCircle,
} from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";

import { BottomNav } from "@/components/bottom-nav";
import { Navbar } from "@/components/navbar";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  getPracticeHistory,
  getPracticeOptions,
  startPractice,
  submitPracticeAnswer,
} from "@/lib/api";
import { formatShortDate } from "@/lib/format";
import { routes } from "@/lib/links";
import type {
  PracticeAnswerResult,
  PracticeHistoryItem,
  PracticeOptionsPayload,
  PracticeSessionPayload,
  PlayQuestion,
} from "@/lib/types";
import { cn } from "@/lib/utils";

const nameStorageKey = "konesans_practice_name";

function inputClass() {
  return "h-12 w-full rounded-2xl border border-white/10 bg-white/[0.045] px-4 text-sm font-bold text-white outline-none transition placeholder:text-slate-500 focus:border-violet-300/70 focus:ring-2 focus:ring-violet-500/20";
}

function answerLabel(key: string) {
  return key.toUpperCase();
}

function PracticeHistory({
  attempts,
  bestScore,
  history,
}: {
  attempts: number;
  bestScore: number;
  history: PracticeHistoryItem[];
}) {
  return (
    <Card className="p-5">
      <div className="flex items-center justify-between gap-3">
        <div>
          <p className="text-sm font-black text-violet-300">Istwa pratik</p>
          <h2 className="mt-1 text-2xl font-black text-white">Score pa w yo</h2>
        </div>
        <History className="h-7 w-7 text-gold" />
      </div>

      <div className="mt-5 grid grid-cols-2 gap-3">
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
          <p className="text-xs text-slate-400">Meyè pratik</p>
          <p className="mt-1 text-2xl font-black text-white">{bestScore} pwen</p>
        </div>
        <div className="rounded-2xl border border-white/10 bg-white/[0.04] p-4">
          <p className="text-xs text-slate-400">Sesyon fini</p>
          <p className="mt-1 text-2xl font-black text-white">{attempts}</p>
        </div>
      </div>

      <div className="mt-5 space-y-3">
        {history.length ? (
          history.slice(0, 6).map((item) => (
            <div
              className="flex items-center justify-between gap-3 rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3"
              key={item.sessionId}
            >
              <div className="min-w-0">
                <p className="truncate text-sm font-black text-white">
                  {item.category?.name ?? "Tout kategori"}
                </p>
                <p className="text-xs text-slate-500">{formatShortDate(item.createdAt, true)}</p>
              </div>
              <p className="shrink-0 text-sm font-black text-gold">
                {item.score}/{item.maxScore}
              </p>
            </div>
          ))
        ) : (
          <p className="rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-sm leading-6 text-slate-400">
            Lè w fini yon pratik, score a ap rete la pou ou swiv pwogrè w.
          </p>
        )}
      </div>
    </Card>
  );
}

export default function PracticePage() {
  const [options, setOptions] = useState<PracticeOptionsPayload | null>(null);
  const [session, setSession] = useState<PracticeSessionPayload | null>(null);
  const [question, setQuestion] = useState<PlayQuestion | null>(null);
  const [playerName, setPlayerName] = useState("");
  const [categoryId, setCategoryId] = useState<number | "">("");
  const [selected, setSelected] = useState("");
  const [feedback, setFeedback] = useState<PracticeAnswerResult | null>(null);
  const [submittedQuestionId, setSubmittedQuestionId] = useState<number | null>(null);
  const [timeLeft, setTimeLeft] = useState(0);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [answering, setAnswering] = useState(false);
  const [error, setError] = useState("");

  const loadOptions = useCallback(async (name?: string) => {
    const payload = await getPracticeOptions(name);
    setOptions(payload);
  }, []);

  useEffect(() => {
    const storedName = window.localStorage.getItem(nameStorageKey) ?? "";
    setPlayerName(storedName);
    loadOptions(storedName)
      .catch((err) => setError(err instanceof Error ? err.message : "Pratik la pa disponib."))
      .finally(() => setLoading(false));
  }, [loadOptions]);

  useEffect(() => {
    if (!question || feedback || submittedQuestionId === question.id) return;
    setTimeLeft(question.time_limit);
    const timer = window.setInterval(() => {
      setTimeLeft((current) => Math.max(current - 1, 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [feedback, question, submittedQuestionId]);

  async function refreshHistory(name: string) {
    const history = await getPracticeHistory(name);
    setOptions((current) =>
      current
        ? {
            ...current,
            history: history.results,
            attempts: history.attempts,
            bestScore: history.bestScore,
          }
        : current,
    );
  }

  async function beginPractice() {
    setStarting(true);
    setError("");
    setFeedback(null);
    setSelected("");
    setSubmittedQuestionId(null);
    try {
      const trimmedName = playerName.trim();
      const payload = await startPractice({ playerName: trimmedName, categoryId });
      window.localStorage.setItem(nameStorageKey, trimmedName);
      setSession(payload);
      setQuestion(payload.question ?? null);
      setPlayerName(trimmedName);
      void refreshHistory(trimmedName).catch(() => {});
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nou pa ka kòmanse pratik la.");
    } finally {
      setStarting(false);
    }
  }

  const submitAnswer = useCallback(
    async (answer: string) => {
      if (!session || !question || submittedQuestionId === question.id) return;
      setAnswering(true);
      setError("");
      setSubmittedQuestionId(question.id);
      try {
        const result = await submitPracticeAnswer(session.sessionId, question.id, answer);
        setFeedback(result);
        if (result.done) {
          const completedSession: PracticeSessionPayload = {
            ...session,
            status: "completed",
            score: result.score ?? session.score,
            questionIndex: result.questionIndex ?? session.total,
            total: result.total ?? session.total,
            maxScore: result.maxScore ?? session.maxScore,
            question: undefined,
          };
          setSession(completedSession);
          setQuestion(null);
          void refreshHistory(session.playerName).catch(() => {});
        } else {
          setSession((current) =>
            current
              ? {
                  ...current,
                  score: result.score ?? current.score,
                  questionIndex: result.questionIndex ?? current.questionIndex,
                  total: result.total ?? current.total,
                  maxScore: result.maxScore ?? current.maxScore,
                }
              : current,
          );
        }
      } catch (err) {
        setSubmittedQuestionId(null);
        setError(err instanceof Error ? err.message : "Repons lan pa pase.");
      } finally {
        setAnswering(false);
      }
    },
    [question, session, submittedQuestionId],
  );

  useEffect(() => {
    if (question && timeLeft === 0 && !feedback && !answering && submittedQuestionId !== question.id) {
      void submitAnswer("timeout");
    }
  }, [answering, feedback, question, submitAnswer, submittedQuestionId, timeLeft]);

  function continueToNext() {
    if (!feedback?.nextQuestion) return;
    setQuestion(feedback.nextQuestion);
    setSession((current) =>
      current
        ? {
            ...current,
            question: feedback.nextQuestion,
            questionIndex: feedback.questionIndex ?? current.questionIndex + 1,
            total: feedback.total ?? current.total,
            score: feedback.score ?? current.score,
          }
        : current,
    );
    setFeedback(null);
    setSelected("");
    setSubmittedQuestionId(null);
  }

  function resetPractice() {
    setSession(null);
    setQuestion(null);
    setFeedback(null);
    setSelected("");
    setSubmittedQuestionId(null);
    setError("");
  }

  const history = options?.history ?? [];
  const attempts = options?.attempts ?? 0;
  const bestScore = options?.bestScore ?? 0;
  const progress = session?.total ? Math.round(((session.questionIndex + 1) / session.total) * 100) : 0;
  const locked = Boolean(feedback) || answering || submittedQuestionId === question?.id;

  if (loading) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center text-white">
        <Loader2 className="h-10 w-10 animate-spin text-violet-300" />
      </main>
    );
  }

  return (
    <main className="arena-shell bottom-safe min-h-screen text-white">
      <Navbar />

      <section className="container grid gap-6 py-8 lg:grid-cols-[1.05fr_0.95fr] lg:items-start lg:py-12">
        <div className="space-y-6">
          <Card className="relative overflow-hidden p-6 sm:p-8">
            <div className="pointer-events-none absolute -right-20 -top-20 h-56 w-56 rounded-full bg-violet-600/25 blur-3xl" />
            <Badge variant="gold">10 kesyon gratis</Badge>
            <h1 className="mt-5 max-w-3xl text-4xl font-black leading-tight text-white sm:text-5xl">
              Teste nivo w sou 10 kesyon.
            </h1>
            <p className="mt-4 max-w-2xl text-base leading-7 text-slate-300">
              Chwazi non w, lanse yon sesyon rapid, epi eseye bat pwòp rekord ou.
            </p>

            <div className="mt-6 grid gap-3 sm:grid-cols-3">
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Gamepad2 className="h-6 w-6 text-violet-300" />
                <p className="mt-2 font-black text-white">10 kesyon</p>
                <p className="text-sm text-slate-400">Chak sesyon</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Clock3 className="h-6 w-6 text-gold" />
                <p className="mt-2 font-black text-white">Tan konte</p>
                <p className="text-sm text-slate-400">Vitès bay plis pwen</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Trophy className="h-6 w-6 text-emerald-300" />
                <p className="mt-2 font-black text-white">Score pèsonèl</p>
                <p className="text-sm text-slate-400">Swiv pwogrè w</p>
              </div>
            </div>
          </Card>

          {!session ? (
            <Card className="p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-black text-violet-300">Kòmanse</p>
                  <h2 className="mt-1 text-2xl font-black text-white">Lanse 10 kesyon</h2>
                </div>
                <Sparkles className="h-7 w-7 text-gold" />
              </div>
              <div className="mt-5 grid gap-4 md:grid-cols-[1fr_0.9fr_auto] md:items-end">
                <label className="block">
                  <span className="mb-2 block text-sm font-bold text-slate-300">Non jwè</span>
                  <input
                    className={inputClass()}
                    placeholder="Egzanp: Jean"
                    value={playerName}
                    onChange={(event) => setPlayerName(event.target.value)}
                  />
                </label>
                <label className="block">
                  <span className="mb-2 block text-sm font-bold text-slate-300">Kategori</span>
                  <select
                    className={inputClass()}
                    value={categoryId}
                    onChange={(event) => setCategoryId(event.target.value ? Number(event.target.value) : "")}
                  >
                    <option className="bg-[#070817]" value="">
                      Tout kategori
                    </option>
                    {options?.categories.map((category) => (
                      <option
                        className="bg-[#070817]"
                        disabled={!category.ready}
                        key={category.id}
                        value={category.id}
                      >
                        {category.icon} {category.name} ({category.questionCount})
                      </option>
                    ))}
                  </select>
                </label>
                <Button disabled={!playerName.trim() || starting} size="lg" onClick={beginPractice}>
                  {starting ? <Loader2 className="h-5 w-5 animate-spin" /> : <Gamepad2 className="h-5 w-5" />}
                  Kòmanse
                </Button>
              </div>
              {error ? (
                <p className="mt-4 rounded-2xl border border-red-400/20 bg-red-500/10 p-3 text-sm font-bold text-red-100">
                  {error}
                </p>
              ) : null}
            </Card>
          ) : null}

          {session && question ? (
            <Card className="p-5 sm:p-6">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <p className="text-sm font-black text-violet-300">
                    Kesyon {session.questionIndex + 1}/{session.total}
                  </p>
                  <h2 className="mt-1 text-2xl font-black text-white">{session.category?.name ?? "Pratik gratis"}</h2>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="muted">{question.points} pwen</Badge>
                  <Badge variant={timeLeft <= 5 ? "live" : "gold"}>{timeLeft}s</Badge>
                </div>
              </div>
              <div className="mt-5 h-2 overflow-hidden rounded-full bg-white/10">
                <div
                  className="h-full rounded-full bg-gradient-to-r from-violet-500 to-gold transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>

              <div className="mt-6 rounded-3xl border border-white/10 bg-white/[0.035] p-5">
                <p className="text-xl font-black leading-8 text-white">{question.text}</p>
              </div>

              <div className="mt-5 grid gap-3 sm:grid-cols-2">
                {question.options.map((option) => {
                  const isSelected = selected === option.key;
                  const isCorrect = feedback?.correct_answer === option.key;
                  const isWrong = feedback && isSelected && !feedback.correct;
                  return (
                    <button
                      className={cn(
                        "rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-left transition hover:border-violet-300/60 hover:bg-violet-500/10",
                        isSelected && "border-violet-300/70 bg-violet-500/15",
                        isCorrect && "border-emerald-300/60 bg-emerald-500/10",
                        isWrong && "border-red-300/60 bg-red-500/10",
                      )}
                      disabled={locked}
                      key={option.key}
                      onClick={() => setSelected(option.key)}
                      type="button"
                    >
                      <span className="mr-3 inline-grid h-8 w-8 place-items-center rounded-full bg-violet-500/20 text-sm font-black text-violet-100">
                        {answerLabel(option.key)}
                      </span>
                      <span className="font-bold text-white">{option.text}</span>
                    </button>
                  );
                })}
              </div>

              {feedback ? (
                <div
                  className={cn(
                    "mt-5 rounded-3xl border p-4",
                    feedback.correct
                      ? "border-emerald-300/20 bg-emerald-500/10"
                      : "border-red-300/20 bg-red-500/10",
                  )}
                >
                  <div className="flex items-start gap-3">
                    {feedback.correct ? (
                      <CheckCircle2 className="mt-1 h-6 w-6 shrink-0 text-emerald-300" />
                    ) : (
                      <XCircle className="mt-1 h-6 w-6 shrink-0 text-red-200" />
                    )}
                    <div>
                      <p className="font-black text-white">
                        {feedback.correct ? "Bon repons" : "Pa t bon repons"} • +{feedback.points_awarded ?? 0} pwen
                      </p>
                      {feedback.explanation ? (
                        <p className="mt-1 text-sm leading-6 text-slate-300">{feedback.explanation}</p>
                      ) : null}
                    </div>
                  </div>
                </div>
              ) : null}

              <div className="mt-6 flex flex-wrap items-center justify-between gap-3">
                <p className="text-sm font-bold text-slate-400">
                  Score: <span className="text-white">{session.score}</span> / {session.maxScore}
                </p>
                {feedback?.nextQuestion ? (
                  <Button onClick={continueToNext}>
                    Kontinye <ArrowRight className="h-4 w-4" />
                  </Button>
                ) : (
                  <Button disabled={!selected || answering || Boolean(feedback)} onClick={() => submitAnswer(selected)}>
                    {answering ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                    Valide repons
                  </Button>
                )}
              </div>
            </Card>
          ) : null}

          {session?.status === "completed" ? (
            <Card className="p-6 text-center sm:p-8">
              <Trophy className="mx-auto h-16 w-16 text-gold" />
              <p className="mt-4 text-sm font-black text-violet-300">Rezilta pratik</p>
              <h2 className="mt-2 text-5xl font-black text-white">
                {session.score}/{session.maxScore}
              </h2>
              <p className="mx-auto mt-4 max-w-xl text-sm leading-6 text-slate-400">
                Bèl sesyon. Eseye rejwe pou bat pwòp rekord ou.
              </p>
              <div className="mt-6 flex flex-wrap justify-center gap-3">
                <Button onClick={resetPractice}>
                  <RotateCcw className="h-4 w-4" />
                  Rejwe 10 kesyon
                </Button>
                <Button asChild variant="ghost">
                  <Link href={routes.tournaments}>
                    Wè tounwa yo <ArrowRight className="h-4 w-4" />
                  </Link>
                </Button>
              </div>
            </Card>
          ) : null}
        </div>

        <div className="space-y-6 lg:sticky lg:top-28">
          <PracticeHistory attempts={attempts} bestScore={bestScore} history={history} />
        </div>
      </section>

      <BottomNav />
    </main>
  );
}
