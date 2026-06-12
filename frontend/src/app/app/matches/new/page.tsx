"use client";

import {
  ArrowLeft,
  CalendarClock,
  Check,
  KeyRound,
  Loader2,
  PlusCircle,
  ShieldCheck,
  Sparkles,
  Trophy,
  Users,
  WalletCards,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import type { FormEvent, ReactNode } from "react";
import { useEffect, useMemo, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { createMatch, generateMatchQuestions, getMatchCreateOptions } from "@/lib/auth";
import type { GeneratedQuestion, MatchCreateOptions, QuestionAssistantPayload } from "@/lib/types";

function localDatetime(hoursFromNow: number) {
  const date = new Date(Date.now() + hoursFromNow * 60 * 60 * 1000);
  date.setMinutes(date.getMinutes() - date.getTimezoneOffset());
  return date.toISOString().slice(0, 16);
}

function readNumber(data: FormData, key: string, fallback = 0) {
  const raw = data.get(key);
  const number = Number(raw);
  return Number.isFinite(number) ? number : fallback;
}

function Field({
  label,
  children,
}: {
  label: string;
  children: ReactNode;
}) {
  return (
    <label className="block">
      <span className="mb-2 block text-sm font-bold text-slate-300">{label}</span>
      {children}
    </label>
  );
}

function inputClass() {
  return "h-14 w-full rounded-2xl border border-white/10 bg-white/[0.055] px-4 text-white outline-none transition placeholder:text-slate-500 focus:border-violet-400/70";
}

function automaticRules({
  totalQuestions,
  timePerQuestion,
  quizDurationMinutes,
  resultsDelayMinutes,
  entryFee,
  platformPct,
}: {
  totalQuestions: number;
  timePerQuestion: number;
  quizDurationMinutes: number;
  resultsDelayMinutes: number;
  entryFee: number;
  platformPct: number;
}) {
  const paymentRule =
    entryFee > 0
      ? `- Frè antre a se ${entryFee} G. Platfòm nan valide peman yo epi retire ${platformPct}% frais sèvis avan distribisyon prim yo.`
      : "- Match sa a gratis; pa gen frè antre pou jwè yo.";

  return [
    "- Chak jwè dwe itilize menm non li te mete lè li enskri a.",
    `- Match la gen ${totalQuestions} kesyon, ak ${timePerQuestion} segonn pou chak kesyon.`,
    `- Chak jwè gen ${quizDurationMinutes} minit pou fini quiz la.`,
    "- Pi gwo nòt la genyen. Si gen egalite, jwè ki fini pi rapid la pase devan.",
    paymentRule,
    "- Itilizasyon plizyè kont, pataj repons, oswa nenpòt tantativ fwod ka fè jwè a diskalifye.",
    `- Rezilta yo parèt apeprè ${resultsDelayMinutes} minit apre match la fini.`,
  ].join("\n");
}

const AI_TOPIC_PRESETS = [
  "Kilti jeneral",
  "Ayiti",
  "Bib",
  "Foutbòl",
  "Syans",
  "Matematik",
  "Sekirite dijital",
  "Biznis",
];

const CATEGORY_PRESET_ALIASES: Record<string, string> = {
  ayiti: "ayiti",
  bib: "bible",
  bible: "bible",
  biznis: "ekonomi",
  ekonomi: "ekonomi",
  foutbol: "sport",
  football: "sport",
  sport: "sport",
  "jewografi": "geographie",
  "kilti-jeneral": "general",
  matematik: "matematik",
  "sekirite-dijital": "sekerite-dijital",
  syans: "syans",
  teknoloji: "technologie",
};

function normalizeTopic(value: string) {
  return value
    .toLowerCase()
    .normalize("NFD")
    .replace(/[\u0300-\u036f]/g, "")
    .replace(/[^a-z0-9]+/g, "-")
    .replace(/^-+|-+$/g, "");
}

function findCategoryForTopic(categories: MatchCreateOptions["categories"], topic: string) {
  const topicSlug = normalizeTopic(topic);
  const aliasedSlug = CATEGORY_PRESET_ALIASES[topicSlug] ?? topicSlug;
  return categories.find((category) => {
    const categorySlug = normalizeTopic(category.slug);
    const categoryName = normalizeTopic(category.name);
    return (
      categorySlug === aliasedSlug ||
      categoryName === topicSlug ||
      categoryName.includes(topicSlug) ||
      topicSlug.includes(categoryName)
    );
  });
}

export default function NewMatchPage() {
  const router = useRouter();
  const [options, setOptions] = useState<MatchCreateOptions | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState("");
  const [entryFee, setEntryFee] = useState(0);
  const [totalQuestions, setTotalQuestions] = useState(10);
  const [timePerQuestion, setTimePerQuestion] = useState(30);
  const [quizDurationMinutes, setQuizDurationMinutes] = useState(10);
  const [resultsDelayMinutes, setResultsDelayMinutes] = useState(15);
  const [firstPct, setFirstPct] = useState(50);
  const [secondPct, setSecondPct] = useState(30);
  const [thirdPct, setThirdPct] = useState(15);
  const [rules, setRules] = useState("");
  const [rulesTouched, setRulesTouched] = useState(false);
  const [categoryId, setCategoryId] = useState<number | "">("");
  const [aiTopic, setAiTopic] = useState("");
  const [aiLevel, setAiLevel] = useState<"mixed" | "easy" | "hard">("mixed");
  const [aiLoading, setAiLoading] = useState(false);
  const [aiError, setAiError] = useState("");
  const [aiPayload, setAiPayload] = useState<QuestionAssistantPayload | null>(null);
  const [generatedQuestions, setGeneratedQuestions] = useState<GeneratedQuestion[]>([]);
  const platformPct = options?.defaults.platformFeePct ?? 5;
  const assistantQuestionLimit = Math.min(options?.limits.maxQuestionsPerMatch || 20, 20);
  const selectedCategory = useMemo(
    () => options?.categories.find((category) => category.id === categoryId) ?? null,
    [categoryId, options?.categories],
  );
  const aiTopicPresets = useMemo(() => {
    const presets = selectedCategory?.name
      ? [selectedCategory.name, ...AI_TOPIC_PRESETS]
      : AI_TOPIC_PRESETS;
    return Array.from(new Set(presets)).slice(0, 8);
  }, [selectedCategory?.name]);
  const assistantTotalPoints = useMemo(
    () => generatedQuestions.reduce((total, question) => total + question.points, 0),
    [generatedQuestions],
  );

  useEffect(() => {
    getMatchCreateOptions()
      .then((payload) => {
        setOptions(payload);
        setEntryFee(payload.defaults.entryFee);
        setTotalQuestions(payload.defaults.totalQuestions);
        setTimePerQuestion(payload.defaults.timePerQuestion);
        setQuizDurationMinutes(payload.defaults.quizDurationMinutes);
        setResultsDelayMinutes(payload.defaults.resultsDelayMinutes);
        setFirstPct(payload.defaults.firstPrizePct);
        setSecondPct(payload.defaults.secondPrizePct);
        setThirdPct(payload.defaults.thirdPrizePct);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : "Ou bezwen konekte.");
        router.replace("/login?next=/app/matches/new");
      })
      .finally(() => setLoading(false));
  }, [router]);

  useEffect(() => {
    if (!options || rulesTouched) return;
    setRules(
      automaticRules({
        totalQuestions,
        timePerQuestion,
        quizDurationMinutes,
        resultsDelayMinutes,
        entryFee,
        platformPct,
      }),
    );
  }, [
    entryFee,
    options,
    platformPct,
    quizDurationMinutes,
    resultsDelayMinutes,
    rulesTouched,
    timePerQuestion,
    totalQuestions,
  ]);

  const distributionTotal = useMemo(
    () => firstPct + secondPct + thirdPct + platformPct,
    [firstPct, secondPct, thirdPct, platformPct],
  );

  function resetAutomaticRules() {
    setRulesTouched(false);
    setRules(
      automaticRules({
        totalQuestions,
        timePerQuestion,
        quizDurationMinutes,
        resultsDelayMinutes,
        entryFee,
        platformPct,
      }),
    );
  }

  function chooseAiTopic(topic: string) {
    setAiTopic(topic);
    const matchedCategory = findCategoryForTopic(options?.categories ?? [], topic);
    if (matchedCategory) {
      setCategoryId(matchedCategory.id);
    }
  }

  async function generateQuestions() {
    setAiLoading(true);
    setAiError("");
    try {
      const payload = await generateMatchQuestions({
        topic: aiTopic,
        categoryId,
        count: totalQuestions,
        level: aiLevel,
      });
      setAiPayload(payload);
      setGeneratedQuestions(payload.questions);
      setTotalQuestions(payload.questions.length);
      setTimePerQuestion(payload.recommendedTimePerQuestion);
      setQuizDurationMinutes(payload.recommendedQuizDurationMinutes);
      if (!rulesTouched) {
        setRules(
          automaticRules({
            totalQuestions: payload.questions.length,
            timePerQuestion: payload.recommendedTimePerQuestion,
            quizDurationMinutes: payload.recommendedQuizDurationMinutes,
            resultsDelayMinutes,
            entryFee,
            platformPct,
          }),
        );
      }
    } catch (err) {
      setAiError(err instanceof Error ? err.message : "Assistant kesyon an pa reponn.");
    } finally {
      setAiLoading(false);
    }
  }

  async function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const data = new FormData(event.currentTarget);
    setSaving(true);
    setError("");

    try {
      const result = await createMatch({
        title: String(data.get("title") ?? ""),
        description: String(data.get("description") ?? ""),
        categoryId: data.get("categoryId")
          ? Number(data.get("categoryId"))
          : "",
        theme: String(data.get("theme") ?? ""),
        maxParticipants: readNumber(data, "maxParticipants", 50),
        scheduledAt: String(data.get("scheduledAt") ?? ""),
        registrationEndDate: String(data.get("registrationEndDate") ?? ""),
        totalQuestions: readNumber(data, "totalQuestions", 10),
        timePerQuestion: readNumber(data, "timePerQuestion", 30),
        quizDurationMinutes: readNumber(data, "quizDurationMinutes", 10),
        resultsDelayMinutes: readNumber(data, "resultsDelayMinutes", 15),
        entryFee: readNumber(data, "entryFee", 0),
        firstPrizePct: readNumber(data, "firstPrizePct", 50),
        secondPrizePct: readNumber(data, "secondPrizePct", 30),
        thirdPrizePct: readNumber(data, "thirdPrizePct", 15),
        accessCode: String(data.get("accessCode") ?? ""),
        ageLimit: data.get("ageLimit") ? Number(data.get("ageLimit")) : "",
        rules: String(data.get("rules") ?? ""),
        generatedQuestions,
      });
      router.replace(`/app/matches/${result.match.slug}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Match la pa kreye.");
      setSaving(false);
    }
  }

  if (loading) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center text-white">
        <Loader2 className="h-10 w-10 animate-spin text-violet-300" />
      </main>
    );
  }

  if (!options) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center px-4 text-white">
        <Card className="max-w-md p-6 text-center">
          <p className="font-black text-white">Pa ka chaje fòm nan.</p>
          <p className="mt-2 text-sm text-slate-400">{error}</p>
        </Card>
      </main>
    );
  }

  return (
    <main className="arena-shell min-h-screen px-4 py-6 text-white">
      <div className="mx-auto max-w-6xl">
        <header className="flex items-center justify-between gap-4">
          <Logo />
          <Button asChild variant="ghost">
            <Link href="/app">
              <ArrowLeft className="h-4 w-4" />
              Dashboard
            </Link>
          </Button>
        </header>

        <section className="grid gap-6 py-10 lg:grid-cols-[0.7fr_0.3fr]">
          <Card className="p-6 sm:p-8">
            <div className="mb-8 flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
              <div>
                <Badge variant="gold">Nouvo konkou</Badge>
                <h1 className="mt-4 text-4xl font-black text-white">
                  Kreye match
                </h1>
                <p className="mt-3 max-w-2xl text-sm leading-6 text-slate-400">
                  Mete paramèt konkou a. Django API a ap valide plan, kredi, ak
                  distribisyon prim yo.
                </p>
              </div>
              <Trophy className="h-12 w-12 text-gold" />
            </div>

            {!options.canCreate ? (
              <div className="rounded-2xl border border-gold/20 bg-gold/10 p-5 text-gold">
                <p className="font-black">{options.reason}</p>
              </div>
            ) : null}

            {error ? (
              <div className="mb-6 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                {error}
              </div>
            ) : null}

            <form className="space-y-8" onSubmit={onSubmit}>
              <div className="grid gap-5 md:grid-cols-2">
                <Field label="Tit match la">
                  <input
                    className={inputClass()}
                    name="title"
                    placeholder="Eg. Konesans Battle Lekòl"
                    required
                  />
                </Field>
                <Field label="Tèm">
                  <select className={inputClass()} name="theme">
                    <option value="">Chwazi tèm</option>
                    {options.themes.map((theme) => (
                      <option key={theme.value} value={theme.value}>
                        {theme.label}
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Kategori">
                  <select
                    className={inputClass()}
                    name="categoryId"
                    value={categoryId}
                    onChange={(event) => setCategoryId(event.target.value ? Number(event.target.value) : "")}
                  >
                    <option value="">Tout kategori</option>
                    {options.categories.map((category) => (
                      <option key={category.id} value={category.id}>
                        {category.icon} {category.name} · {category.questionCount} kesyon
                      </option>
                    ))}
                  </select>
                </Field>
                <Field label="Kòd aksè">
                  <div className="relative">
                    <KeyRound className="pointer-events-none absolute left-4 top-1/2 h-5 w-5 -translate-y-1/2 text-violet-300" />
                    <input
                      className={`${inputClass()} pl-12`}
                      name="accessCode"
                      placeholder="Opsyonèl"
                    />
                  </div>
                </Field>
              </div>

              <Field label="Deskripsyon">
                <textarea
                  className="min-h-28 w-full rounded-2xl border border-white/10 bg-white/[0.055] px-4 py-3 text-white outline-none transition placeholder:text-slate-500 focus:border-violet-400/70"
                  name="description"
                  placeholder="Yon ti deskripsyon pou patisipan yo..."
                />
              </Field>

              <div className="rounded-3xl border border-violet-400/15 bg-violet-500/[0.06] p-5">
                <div className="mb-5 flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
                  <div>
                    <p className="flex items-center gap-2 text-sm font-black text-violet-300">
                      <Sparkles className="h-4 w-4 text-gold" />
                      Assistant IA kesyon
                    </p>
                    <h2 className="mt-1 text-2xl font-black text-white">
                      Prepare kesyon match la
                    </h2>
                    <p className="mt-2 max-w-2xl text-sm leading-6 text-slate-400">
                      Li pran kesyon nan bank la avan, chwazi difikilte, pwen,
                      epi pwopoze tan selon nivo challenge la.
                    </p>
                  </div>
                  {generatedQuestions.length ? (
                    <Badge variant="gold">
                      {generatedQuestions.length} kesyon • {assistantTotalPoints} pwen
                    </Badge>
                  ) : null}
                </div>

                <div className="mb-4 flex flex-wrap gap-2">
                  {aiTopicPresets.map((topic) => (
                    <button
                      className={`rounded-full border px-3 py-2 text-xs font-black transition ${
                        aiTopic === topic
                          ? "border-gold/70 bg-gold/15 text-gold"
                          : "border-white/10 bg-white/[0.04] text-slate-300 hover:border-violet-300/50 hover:text-white"
                      }`}
                      key={topic}
                      type="button"
                      onClick={() => chooseAiTopic(topic)}
                    >
                      {topic}
                    </button>
                  ))}
                </div>

                <div className="grid gap-4 lg:grid-cols-[1fr_0.25fr_0.3fr_0.28fr]">
                  <Field label="Sijè">
                    <input
                      className={inputClass()}
                      placeholder="Eg. Kilti jeneral, Bib, foutbòl..."
                      value={aiTopic}
                      onChange={(event) => setAiTopic(event.target.value)}
                    />
                  </Field>
                  <Field label="Kantite">
                    <input
                      className={inputClass()}
                      max={assistantQuestionLimit}
                      min={1}
                      type="number"
                      value={totalQuestions}
                      onChange={(event) => {
                        const nextValue = Number(event.target.value);
                        setTotalQuestions(Number.isFinite(nextValue) ? nextValue : 1);
                      }}
                    />
                  </Field>
                  <Field label="Nivo">
                    <select
                      className={inputClass()}
                      value={aiLevel}
                      onChange={(event) => setAiLevel(event.target.value as "mixed" | "easy" | "hard")}
                    >
                      <option value="mixed">Melanje</option>
                      <option value="easy">Pi fasil</option>
                      <option value="hard">Pi difisil</option>
                    </select>
                  </Field>
                  <div className="flex items-end">
                    <Button
                      className="h-14 w-full"
                      disabled={aiLoading}
                      type="button"
                      variant="gold"
                      onClick={generateQuestions}
                    >
                      {aiLoading ? <Loader2 className="h-5 w-5 animate-spin" /> : <Sparkles className="h-5 w-5" />}
                      Prepare
                    </Button>
                  </div>
                </div>

                {aiError ? (
                  <p className="mt-4 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                    {aiError}
                  </p>
                ) : null}

                {generatedQuestions.length ? (
                  <div className="mt-5 grid gap-3">
                    <div className="grid gap-3 sm:grid-cols-3">
                      <div className="rounded-2xl border border-white/10 bg-black/15 p-4">
                        <p className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">Kesyon</p>
                        <p className="mt-2 text-2xl font-black text-white">{generatedQuestions.length}</p>
                      </div>
                      <div className="rounded-2xl border border-white/10 bg-black/15 p-4">
                        <p className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">Total pwen</p>
                        <p className="mt-2 text-2xl font-black text-gold">{assistantTotalPoints}</p>
                      </div>
                      <div className="rounded-2xl border border-white/10 bg-black/15 p-4">
                        <p className="text-xs font-black uppercase tracking-[0.2em] text-slate-500">Dire quiz</p>
                        <p className="mt-2 text-2xl font-black text-white">{aiPayload?.recommendedQuizDurationMinutes ?? quizDurationMinutes} min</p>
                      </div>
                    </div>

                    {aiPayload?.note ? (
                      <p className="rounded-2xl border border-violet-300/15 bg-violet-500/10 px-4 py-3 text-xs font-bold leading-5 text-violet-100">
                        {aiPayload.note}
                      </p>
                    ) : null}

                    {generatedQuestions.slice(0, 6).map((item, index) => (
                      <div
                        className="rounded-2xl border border-white/10 bg-black/15 p-4"
                        key={`${item.text}-${index}`}
                      >
                        <div className="mb-2 flex flex-wrap gap-2">
                          <Badge variant="muted">{item.difficulty}</Badge>
                          <Badge variant="gold">{item.points} pwen</Badge>
                          <Badge variant="default">{item.timeLimit}s</Badge>
                        </div>
                        <p className="text-sm font-bold leading-6 text-white">{item.text}</p>
                      </div>
                    ))}
                    {generatedQuestions.length > 6 ? (
                      <p className="text-xs font-bold text-slate-500">
                        +{generatedQuestions.length - 6} lòt kesyon ap antre nan match la.
                      </p>
                    ) : null}
                  </div>
                ) : null}
              </div>

              <div className="grid gap-5 md:grid-cols-2">
                <Field label="Dat/lè match la">
                  <input
                    className={inputClass()}
                    defaultValue={localDatetime(3)}
                    name="scheduledAt"
                    required
                    type="datetime-local"
                  />
                </Field>
                <Field label="Fen enskripsyon">
                  <input
                    className={inputClass()}
                    defaultValue={localDatetime(2)}
                    name="registrationEndDate"
                    type="datetime-local"
                  />
                </Field>
                <Field label="Patisipan maksimòm">
                  <input
                    className={inputClass()}
                    defaultValue={options.defaults.maxParticipants}
                    max={options.limits.maxParticipantsPerMatch || undefined}
                    min={1}
                    name="maxParticipants"
                    required
                    type="number"
                  />
                </Field>
                <Field label="Kantite kesyon">
                  <input
                    className={inputClass()}
                    max={options.limits.maxQuestionsPerMatch || undefined}
                    min={1}
                    name="totalQuestions"
                    value={totalQuestions}
                    onChange={(event) => setTotalQuestions(Number(event.target.value))}
                    required
                    type="number"
                  />
                </Field>
                <Field label="Segonn pa kesyon">
                  <input
                    className={inputClass()}
                    min={5}
                    name="timePerQuestion"
                    value={timePerQuestion}
                    onChange={(event) => setTimePerQuestion(Number(event.target.value))}
                    required
                    type="number"
                  />
                </Field>
                <Field label="Dire quiz la (minit)">
                  <input
                    className={inputClass()}
                    min={1}
                    name="quizDurationMinutes"
                    value={quizDurationMinutes}
                    onChange={(event) => setQuizDurationMinutes(Number(event.target.value))}
                    required
                    type="number"
                  />
                </Field>
                <Field label="Rezilta apre (minit)">
                  <input
                    className={inputClass()}
                    min={0}
                    name="resultsDelayMinutes"
                    value={resultsDelayMinutes}
                    onChange={(event) => setResultsDelayMinutes(Number(event.target.value))}
                    required
                    type="number"
                  />
                </Field>
                <Field label="Limit laj">
                  <input
                    className={inputClass()}
                    min={0}
                    name="ageLimit"
                    placeholder="Opsyonèl"
                    type="number"
                  />
                </Field>
              </div>

              <div className="rounded-3xl border border-white/10 bg-white/[0.035] p-5">
                <div className="mb-5 flex items-center justify-between gap-4">
                  <div>
                    <p className="text-sm font-black text-violet-300">Peman ak prim</p>
                    <h2 className="mt-1 text-2xl font-black text-white">
                      Distribisyon lajan
                    </h2>
                  </div>
                  <Badge variant={distributionTotal === 100 ? "success" : "live"}>
                    {distributionTotal}%
                  </Badge>
                </div>
                <div className="grid gap-5 md:grid-cols-4">
                  <Field label="Frè antre">
                    <input
                      className={inputClass()}
                      defaultValue={options.defaults.entryFee}
                      min={0}
                      name="entryFee"
                      onChange={(event) => setEntryFee(Number(event.target.value))}
                      type="number"
                    />
                  </Field>
                  <Field label="1ye pri %">
                    <input
                      className={inputClass()}
                      defaultValue={options.defaults.firstPrizePct}
                      name="firstPrizePct"
                      onChange={(event) => setFirstPct(Number(event.target.value))}
                      type="number"
                    />
                  </Field>
                  <Field label="2yèm pri %">
                    <input
                      className={inputClass()}
                      defaultValue={options.defaults.secondPrizePct}
                      name="secondPrizePct"
                      onChange={(event) => setSecondPct(Number(event.target.value))}
                      type="number"
                    />
                  </Field>
                  <Field label="3yèm pri %">
                    <input
                      className={inputClass()}
                      defaultValue={options.defaults.thirdPrizePct}
                      name="thirdPrizePct"
                      onChange={(event) => setThirdPct(Number(event.target.value))}
                      type="number"
                    />
                  </Field>
                </div>
                <p className="mt-4 text-sm text-slate-400">
                  Platfòm nan pran {platformPct}% otomatikman. Si frè antre a pi
                  gran pase 0, yon kredi ap itilize.
                </p>
                {entryFee > 0 && options.creditBalance < 1 ? (
                  <p className="mt-3 rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
                    Ou pa gen kredi ase pou match peye.
                  </p>
                ) : null}
              </div>

              <div>
                <div className="mb-2 flex flex-wrap items-center justify-between gap-3">
                  <span className="block text-sm font-bold text-slate-300">
                    Règleman
                  </span>
                  <Button
                    size="sm"
                    type="button"
                    variant="ghost"
                    onClick={resetAutomaticRules}
                  >
                    <Sparkles className="h-4 w-4 text-gold" />
                    Ranpli otomatik
                  </Button>
                </div>
                <textarea
                  className="min-h-28 w-full rounded-2xl border border-white/10 bg-white/[0.055] px-4 py-3 text-white outline-none transition placeholder:text-slate-500 focus:border-violet-400/70"
                  name="rules"
                  placeholder="Règ jwèt la, kondisyon, anti-fraud..."
                  value={rules}
                  onChange={(event) => {
                    setRulesTouched(true);
                    setRules(event.target.value);
                  }}
                />
                <p className="mt-2 text-xs text-slate-500">
                  Règleman yo kreye otomatikman selon paramèt match la, men ou ka modifye yo.
                </p>
              </div>

              <div className="flex flex-col gap-3 sm:flex-row">
                <Button
                  className="flex-1"
                  data-testid="create-match-submit"
                  disabled={!options.canCreate || saving}
                  size="lg"
                  type="submit"
                >
                  {saving ? <Loader2 className="h-5 w-5 animate-spin" /> : <PlusCircle className="h-5 w-5" />}
                  Kreye match la
                </Button>
                <Button asChild size="lg" variant="ghost">
                  <Link href="/app">Anile</Link>
                </Button>
              </div>
            </form>
          </Card>

          <aside className="space-y-5">
            <Card className="p-5">
              <ShieldCheck className="h-9 w-9 text-emerald-300" />
              <h2 className="mt-4 text-2xl font-black text-white">
                {options.subscription?.planName ?? "Pa gen plan"}
              </h2>
              <div className="mt-4 space-y-3 text-sm text-slate-300">
                <p className="flex items-center gap-2">
                  <Check className="h-4 w-4 text-emerald-300" />
                  {options.monthlyMatches}/{options.limits.maxMatchesPerMonth || "∞"} match mwa sa
                </p>
                <p className="flex items-center gap-2">
                  <Users className="h-4 w-4 text-violet-300" />
                  {options.limits.maxParticipantsPerMatch || "∞"} patisipan / match
                </p>
                <p className="flex items-center gap-2">
                  <Trophy className="h-4 w-4 text-gold" />
                  {options.limits.maxQuestionsPerMatch || "∞"} kesyon / match
                </p>
                <p className="flex items-center gap-2">
                  <WalletCards className="h-4 w-4 text-gold" />
                  {options.creditBalance} kredi rete
                </p>
              </div>
            </Card>

            <Card className="p-5">
              <CalendarClock className="h-9 w-9 text-violet-300" />
              <h2 className="mt-4 text-xl font-black text-white">
                Apre match la kreye
              </h2>
              <p className="mt-3 text-sm leading-6 text-slate-400">
                Ou pral ale sou paj detay match la pou valide patisipan yo,
                importer Excel, lanse match la, epi swiv rezilta yo.
              </p>
            </Card>
          </aside>
        </section>
      </div>
    </main>
  );
}
