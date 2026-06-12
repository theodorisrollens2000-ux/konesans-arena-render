"use client";

import { ArrowRight, Clock3, Gamepad2, Loader2, Medal, ShieldCheck, Trophy } from "lucide-react";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getPlayerMatch, logPlayerSecurityEvent, startPlayerMatch, submitPlayerAnswer } from "@/lib/api";
import type { PlayerAnswerResult, PlayerMatchPayload, PlayQuestion } from "@/lib/types";
import { cn } from "@/lib/utils";

function answerLabel(key: string) {
  return key.toUpperCase();
}

export default function PlayerMatchPlayPage() {
  const params = useParams<{ slug: string; token: string }>();
  const router = useRouter();
  const [data, setData] = useState<PlayerMatchPayload | null>(null);
  const [question, setQuestion] = useState<PlayQuestion | null>(null);
  const [questionIndex, setQuestionIndex] = useState(0);
  const [total, setTotal] = useState(0);
  const [maxScore, setMaxScore] = useState(0);
  const [score, setScore] = useState(0);
  const [timeLeft, setTimeLeft] = useState(0);
  const [timerArmed, setTimerArmed] = useState(false);
  const [selected, setSelected] = useState("");
  const [feedback, setFeedback] = useState<PlayerAnswerResult | null>(null);
  const [redirectUrl, setRedirectUrl] = useState("");
  const [submittedQuestionId, setSubmittedQuestionId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [starting, setStarting] = useState(false);
  const [answering, setAnswering] = useState(false);
  const [error, setError] = useState("");
  const [securityShielded, setSecurityShielded] = useState(false);
  const [securityMessage, setSecurityMessage] = useState("");

  useEffect(() => {
    getPlayerMatch(params.slug, params.token)
      .then((payload) => {
        setData(payload);
        setQuestion(payload.state.question ?? null);
        setQuestionIndex(payload.state.questionIndex);
        setTotal(payload.state.total);
        setMaxScore(payload.state.maxScore);
        setScore(payload.state.score);
        if (payload.participant.score !== null) {
          router.replace(payload.state.resultUrl);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Match la pa disponib."))
      .finally(() => setLoading(false));
  }, [params.slug, params.token, router]);

  useEffect(() => {
    if (!question || feedback || submittedQuestionId === question.id) {
      setTimerArmed(false);
      return;
    }
    setTimerArmed(true);
    setTimeLeft(question.time_limit);
    const timer = window.setInterval(() => {
      setTimeLeft((current) => Math.max(current - 1, 0));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [feedback, question, submittedQuestionId]);

  const submitAnswer = useCallback(
    async (answer: string) => {
      if (!question || submittedQuestionId === question.id) return;
      setAnswering(true);
      setError("");
      setTimerArmed(false);
      setSubmittedQuestionId(question.id);

      try {
        const result = await submitPlayerAnswer(params.slug, params.token, question.id, answer);
        setFeedback(result);
        setScore(result.score ?? score);
        if (result.redirectUrl) {
          setRedirectUrl(result.redirectUrl);
        }
      } catch (err) {
        setSubmittedQuestionId(null);
        setError(err instanceof Error ? err.message : "Repons lan pa pase.");
      } finally {
        setAnswering(false);
      }
    },
    [params.slug, params.token, question, score, submittedQuestionId],
  );

  const sendSecurityEvent = useCallback(
    (eventType: string, detail: Record<string, unknown> = {}) => {
      void logPlayerSecurityEvent(params.slug, params.token, eventType, detail);
    },
    [params.slug, params.token],
  );

  async function enterProtectedMode() {
    try {
      if (document.fullscreenElement) return;
      await document.documentElement.requestFullscreen?.();
    } catch {
      sendSecurityEvent("fullscreen_unavailable");
    }
  }

  useEffect(() => {
    if (!question || feedback?.done) return;

    const shield = (message: string, eventType: string, detail: Record<string, unknown> = {}) => {
      setSecurityMessage(message);
      setSecurityShielded(true);
      sendSecurityEvent(eventType, detail);
    };

    const onVisibilityChange = () => {
      if (document.hidden) {
        shield("Match la pwoteje. Retounen sou paj la pou kontinye.", "visibility_hidden");
      }
    };
    const onBlur = () => {
      shield("Pa kite fenèt match la pandan kesyon yo ap mache.", "window_blur");
    };
    const onFullscreenChange = () => {
      if (!document.fullscreenElement) {
        shield("Match la dwe rete an fullscreen pandan w ap jwe.", "fullscreen_exit");
      }
    };
    const blockEvent = (event: Event) => {
      event.preventDefault();
      shield("Aksyon sa a bloke pandan match la.", `blocked_${event.type}`);
    };
    const onKeyDown = (event: KeyboardEvent) => {
      const key = event.key.toLowerCase();
      const blockedCombo =
        event.key === "PrintScreen" ||
        ((event.metaKey || event.ctrlKey) && ["c", "p", "s", "u"].includes(key));
      if (!blockedCombo) return;
      event.preventDefault();
      shield("Raccourci sa a bloke pandan match la.", "blocked_shortcut", {
        key: event.key,
        ctrl: event.ctrlKey,
        meta: event.metaKey,
      });
    };
    const onBeforeUnload = (event: BeforeUnloadEvent) => {
      sendSecurityEvent("before_unload");
      event.preventDefault();
      event.returnValue = "";
      return "";
    };

    document.addEventListener("visibilitychange", onVisibilityChange);
    document.addEventListener("fullscreenchange", onFullscreenChange);
    document.addEventListener("contextmenu", blockEvent);
    document.addEventListener("copy", blockEvent);
    document.addEventListener("cut", blockEvent);
    document.addEventListener("paste", blockEvent);
    window.addEventListener("blur", onBlur);
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("beforeunload", onBeforeUnload);

    return () => {
      document.removeEventListener("visibilitychange", onVisibilityChange);
      document.removeEventListener("fullscreenchange", onFullscreenChange);
      document.removeEventListener("contextmenu", blockEvent);
      document.removeEventListener("copy", blockEvent);
      document.removeEventListener("cut", blockEvent);
      document.removeEventListener("paste", blockEvent);
      window.removeEventListener("blur", onBlur);
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("beforeunload", onBeforeUnload);
    };
  }, [feedback?.done, question, sendSecurityEvent]);

  useEffect(() => {
    if (timerArmed && question && timeLeft === 0 && !feedback && !answering && submittedQuestionId !== question.id) {
      void submitAnswer("timeout");
    }
  }, [answering, feedback, question, submitAnswer, submittedQuestionId, timeLeft, timerArmed]);

  async function start() {
    setStarting(true);
    setError("");
    try {
      await enterProtectedMode();
      const payload = await startPlayerMatch(params.slug, params.token);
      if ("redirectUrl" in payload && typeof payload.redirectUrl === "string") {
        router.replace(payload.redirectUrl);
        return;
      }
      setData(payload);
      setQuestion(payload.question ?? payload.state.question ?? null);
      setQuestionIndex(payload.questionIndex ?? payload.state.questionIndex);
      setTotal(payload.total ?? payload.state.total);
      setMaxScore(payload.maxScore ?? payload.state.maxScore);
      setScore(payload.score ?? payload.state.score);
      setFeedback(null);
      setSelected("");
      setSubmittedQuestionId(null);
      setTimerArmed(false);
      setSecurityShielded(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Nou pa ka kòmanse match la.");
    } finally {
      setStarting(false);
    }
  }

  function continueToNext() {
    if (!feedback?.nextQuestion) return;
    setQuestion(feedback.nextQuestion);
    setQuestionIndex(feedback.questionIndex ?? questionIndex + 1);
    setTotal(feedback.total ?? total);
    setFeedback(null);
    setSelected("");
    setSubmittedQuestionId(null);
    setTimerArmed(false);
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
          <p className="text-xl font-black text-white">Nou pa jwenn aksè sa a.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
          <Button asChild className="mt-5" variant="ghost">
            <Link href={`/matches/${params.slug}`}>Retounen sou match la</Link>
          </Button>
        </Card>
      </main>
    );
  }

  const { match, participant, state } = data;
  const progress = total ? Math.round(((questionIndex + 1) / total) * 100) : 0;
  const locked = Boolean(feedback) || answering || submittedQuestionId === question?.id;

  return (
    <main className={cn("arena-shell min-h-screen px-4 py-6 text-white", question && "select-none")}>
      {securityShielded ? (
        <div className="fixed inset-0 z-[80] grid place-items-center bg-[#050614]/92 px-4 backdrop-blur-xl">
          <Card className="max-w-md p-6 text-center">
            <ShieldCheck className="mx-auto h-12 w-12 text-gold" />
            <h2 className="mt-4 text-2xl font-black text-white">Match pwoteje</h2>
            <p className="mt-3 text-sm leading-6 text-slate-400">
              {securityMessage || "Retounen an fullscreen pou kontinye match la."}
            </p>
            <Button
              className="mt-5"
              size="lg"
              onClick={async () => {
                await enterProtectedMode();
                sendSecurityEvent("protection_resumed");
                setSecurityShielded(false);
              }}
            >
              Kontinye match la
            </Button>
          </Card>
        </div>
      ) : null}
      <div className="mx-auto max-w-5xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href={`/matches/${match.slug}`}>Match la</Link>
          </Button>
        </header>

        <section className="py-8">
          <Card className="overflow-hidden">
            <div className="border-b border-white/10 bg-white/[0.035] p-5">
              <div className="flex flex-wrap items-center justify-between gap-4">
                <div>
                  <p className="text-sm font-black text-violet-300">{participant.playerName}</p>
                  <h1 className="mt-1 text-2xl font-black text-white sm:text-4xl">
                    {match.title}
                  </h1>
                </div>
                <div className="flex flex-wrap gap-2">
                  <Badge variant="gold">{score} pwen</Badge>
                  <Badge variant="muted">{maxScore} max</Badge>
                </div>
              </div>
            </div>

            {!state.canPlay && !question ? (
              <div className="grid gap-5 p-6 text-center sm:p-10">
                <ShieldCheck className="mx-auto h-12 w-12 text-violet-300" />
                <h2 className="text-3xl font-black text-white">Match la poko ouvè pou ou.</h2>
                <p className="mx-auto max-w-xl text-slate-400">
                  Ou bezwen apwobasyon òganizatè a epi match la dwe lanse avan ou kòmanse.
                </p>
                <Button asChild className="mx-auto" variant="ghost">
                  <Link href={participant.confirmationUrl}>Tcheke konfimasyon mwen</Link>
                </Button>
              </div>
            ) : !question ? (
              <div className="grid gap-5 p-6 text-center sm:p-10">
                <Gamepad2 className="mx-auto h-14 w-14 text-violet-300" />
                <h2 className="text-3xl font-black text-white">Pare pou kòmanse?</h2>
                <p className="mx-auto max-w-xl text-slate-400">
                  Lè ou peze kòmanse, timer premye kesyon an ap demare.
                </p>
                {error ? (
                  <p className="mx-auto rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                    {error}
                  </p>
                ) : null}
                <Button
                  className="mx-auto"
                  data-testid="start-match-play"
                  disabled={starting}
                  size="lg"
                  onClick={start}
                >
                  {starting ? <Loader2 className="h-5 w-5 animate-spin" /> : <Gamepad2 className="h-5 w-5" />}
                  Kòmanse match la
                </Button>
              </div>
            ) : (
              <div className="grid gap-6 p-5 sm:p-8 lg:grid-cols-[1fr_0.34fr]">
                <div>
                  <div className="mb-6">
                    <div className="mb-3 flex items-center justify-between gap-4 text-sm font-bold text-slate-400">
                      <span>
                        Kesyon {questionIndex + 1} / {total}
                      </span>
                      <span>{progress}%</span>
                    </div>
                    <div className="h-2 overflow-hidden rounded-full bg-white/10">
                      <div
                        className="h-full rounded-full bg-violet-500 transition-all"
                        style={{ width: `${progress}%` }}
                      />
                    </div>
                  </div>

                  <div className="rounded-3xl border border-white/10 bg-white/[0.045] p-5 sm:p-7">
                    <div className="mb-5 flex flex-wrap gap-2">
                      <Badge variant="gold">{question.points} pwen</Badge>
                      <Badge variant="muted">{question.difficulty}</Badge>
                    </div>
                    <h2 className="text-2xl font-black leading-tight text-white sm:text-4xl">
                      {question.text}
                    </h2>
                  </div>

                  <div className="mt-5 grid gap-3 sm:grid-cols-2">
                    {question.options.map((option) => {
                      const isSelected = selected === option.key;
                      return (
                        <button
                          data-testid="answer-option"
                          className={cn(
                            "rounded-3xl border border-white/10 bg-white/[0.045] p-4 text-left transition hover:border-violet-300/50 hover:bg-violet-500/10 disabled:cursor-not-allowed disabled:opacity-70",
                            isSelected && "border-violet-300/70 bg-violet-500/15",
                          )}
                          disabled={locked}
                          key={option.key}
                          onClick={() => setSelected(option.key)}
                          type="button"
                        >
                          <span className="mr-3 inline-grid h-9 w-9 place-items-center rounded-full bg-violet-500/20 text-sm font-black text-violet-100">
                            {answerLabel(option.key)}
                          </span>
                          <span className="font-bold text-white">{option.text}</span>
                        </button>
                      );
                    })}
                  </div>

                  {feedback ? (
                    <Card className="mt-5 p-5">
                      <p className={cn("text-lg font-black", feedback.correct ? "text-emerald-200" : "text-red-100")}>
                        {feedback.correct ? "Bon repons" : "Repons lan pa bon"}
                      </p>
                      <p className="mt-2 text-sm text-slate-400">
                        +{feedback.points_awarded ?? 0} / {feedback.question_points ?? question.points} pwen
                        {typeof feedback.answered_in === "number" ? ` • ${feedback.answered_in}s` : ""}
                      </p>
                      {feedback.explanation ? (
                        <p className="mt-3 text-sm leading-6 text-slate-300">{feedback.explanation}</p>
                      ) : null}
                      <div className="mt-5">
                        {feedback.done ? (
                          <Button asChild size="lg" variant="gold">
                            <Link href={redirectUrl || participant.resultUrl}>
                              Wè rezilta mwen <ArrowRight className="h-5 w-5" />
                            </Link>
                          </Button>
                        ) : (
                          <Button data-testid="continue-answer" size="lg" onClick={continueToNext}>
                            Kontinye <ArrowRight className="h-5 w-5" />
                          </Button>
                        )}
                      </div>
                    </Card>
                  ) : (
                    <Button
                      className="mt-5 w-full sm:w-auto"
                      data-testid="submit-answer"
                      disabled={!selected || answering}
                      size="lg"
                      onClick={() => submitAnswer(selected)}
                    >
                      {answering ? <Loader2 className="h-5 w-5 animate-spin" /> : <ArrowRight className="h-5 w-5" />}
                      Valide repons lan
                    </Button>
                  )}
                  {error ? (
                    <p className="mt-4 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                      {error}
                    </p>
                  ) : null}
                </div>

                <aside className="space-y-4">
                  <Card className="p-5 text-center">
                    <Clock3 className="mx-auto h-8 w-8 text-gold" />
                    <p className="mt-3 text-5xl font-black text-white">{timeLeft}s</p>
                    <p className="text-sm text-slate-400">Tan kesyon an</p>
                  </Card>
                  <Card className="p-5">
                    <Medal className="h-7 w-7 text-gold" />
                    <p className="mt-3 text-sm font-black text-violet-300">Score</p>
                    <p className="mt-1 text-3xl font-black text-white">{score} pwen</p>
                  </Card>
                  <Card className="p-5">
                    <Trophy className="h-7 w-7 text-gold" />
                    <p className="mt-3 text-sm leading-6 text-slate-400">
                      Pi vit ou reponn byen, pi gwo pati pwen kesyon an ou pran.
                    </p>
                  </Card>
                </aside>
              </div>
            )}
          </Card>
        </section>
      </div>
    </main>
  );
}
