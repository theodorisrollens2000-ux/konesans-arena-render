import type {
  HomePayload,
  JoinMatchInput,
  JoinMatchResult,
  LeaderboardPayload,
  PracticeAnswerResult,
  PracticeHistoryPayload,
  PracticeOptionsPayload,
  PracticeSessionPayload,
  PlayerAnswerResult,
  PlayerMatchPayload,
  PlayerMatchResultPayload,
  PlayerProfilePayload,
  PlayerStartResult,
  PublicMatchPayload,
  TournamentDetailPayload,
  TournamentListPayload,
} from "@/lib/types";

const PUBLIC_API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api";
const INTERNAL_API_BASE_URL =
  process.env.INTERNAL_API_BASE_URL ?? PUBLIC_API_BASE_URL;
const PUBLIC_DJANGO_BASE_URL =
  process.env.NEXT_PUBLIC_DJANGO_BASE_URL ?? "http://127.0.0.1:8000";

function apiBaseUrl() {
  return typeof window === "undefined" ? INTERNAL_API_BASE_URL : PUBLIC_API_BASE_URL;
}

function normalizeBackendUrls<T>(payload: T): T {
  const publicBase = PUBLIC_DJANGO_BASE_URL.replace(/\/$/, "");
  const localOrigins = ["http://127.0.0.1:8000", "http://localhost:8000"];

  function normalize(value: unknown): unknown {
    if (typeof value === "string") {
      return localOrigins.reduce(
        (current, origin) => current.replaceAll(origin, publicBase),
        value,
      );
    }
    if (Array.isArray(value)) {
      return value.map((item) => normalize(item));
    }
    if (value && typeof value === "object") {
      return Object.fromEntries(
        Object.entries(value).map(([key, item]) => [key, normalize(item)]),
      );
    }
    return value;
  }

  return normalize(payload) as T;
}

export async function getHomeData(): Promise<HomePayload> {
  const response = await fetch(`${apiBaseUrl()}/home/`, {
    next: { revalidate: 30 },
  });

  if (!response.ok) {
    throw new Error("Sèvè a pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as HomePayload);
}

export async function getPublicMatch(slug: string): Promise<PublicMatchPayload> {
  const response = await fetch(`${apiBaseUrl()}/matches/${slug}/public/`, {
    next: { revalidate: 10 },
  });

  if (!response.ok) {
    throw new Error("Match la pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as PublicMatchPayload);
}

export async function getTournaments(status?: string): Promise<TournamentListPayload> {
  const suffix = status ? `?status=${encodeURIComponent(status)}` : "";
  const response = await fetch(`${apiBaseUrl()}/tournaments/${suffix}`, {
    next: { revalidate: 30 },
  });

  if (!response.ok) {
    throw new Error("Tounwa yo pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as TournamentListPayload);
}

export async function getTournamentDetail(slug: string): Promise<TournamentDetailPayload> {
  const response = await fetch(`${apiBaseUrl()}/tournaments/${encodeURIComponent(slug)}/`, {
    next: { revalidate: 30 },
  });

  if (!response.ok) {
    throw new Error("Tounwa sa a pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as TournamentDetailPayload);
}

export async function getLeaderboard(): Promise<LeaderboardPayload> {
  const response = await fetch(`${apiBaseUrl()}/leaderboard/`, {
    next: { revalidate: 30 },
  });

  if (!response.ok) {
    throw new Error("Classement lan pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as LeaderboardPayload);
}

export async function getPlayerProfile(playerName: string): Promise<PlayerProfilePayload> {
  const response = await fetch(`${apiBaseUrl()}/players/${encodeURIComponent(playerName)}/`, {
    next: { revalidate: 30 },
  });

  if (!response.ok) {
    throw new Error("Profil jwè sa a pa disponib pou kounye a.");
  }

  return normalizeBackendUrls((await response.json()) as PlayerProfilePayload);
}

export async function joinPublicMatch(
  slug: string,
  input: JoinMatchInput,
): Promise<JoinMatchResult> {
  const response = await fetch(`${apiBaseUrl()}/matches/${slug}/public/`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(input),
  });
  const payload = (await response.json().catch(() => ({}))) as JoinMatchResult & {
    detail?: string;
  };

  if (!response.ok) {
    throw new Error(payload.detail ?? "Enskripsyon an pa pase.");
  }

  return payload;
}

async function readApiJson<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    ...init,
    headers: {
      "Content-Type": "application/json",
      ...(init?.headers ?? {}),
    },
  });
  const payload = (await response.json().catch(() => ({}))) as T & {
    detail?: string;
  };

  if (!response.ok) {
    throw new Error(payload.detail ?? "Aksyon an pa pase.");
  }

  return payload;
}

export async function getPlayerMatch(slug: string, token: string) {
  return readApiJson<PlayerMatchPayload>(
    `/matches/${encodeURIComponent(slug)}/players/${encodeURIComponent(token)}/`,
    { cache: "no-store" },
  );
}

export async function startPlayerMatch(slug: string, token: string) {
  return readApiJson<PlayerStartResult>(
    `/matches/${encodeURIComponent(slug)}/players/${encodeURIComponent(token)}/start/`,
    { method: "POST", body: JSON.stringify({}) },
  );
}

export async function submitPlayerAnswer(
  slug: string,
  token: string,
  questionId: number,
  answer: string,
) {
  return readApiJson<PlayerAnswerResult>(
    `/matches/${encodeURIComponent(slug)}/players/${encodeURIComponent(token)}/answer/`,
    {
      method: "POST",
      body: JSON.stringify({ questionId, answer }),
    },
  );
}

export async function logPlayerSecurityEvent(
  slug: string,
  token: string,
  eventType: string,
  detail: Record<string, unknown> = {},
) {
  return readApiJson<{ ok: boolean; eventId?: number }>(
    `/matches/${encodeURIComponent(slug)}/players/${encodeURIComponent(token)}/security-event/`,
    {
      method: "POST",
      body: JSON.stringify({ eventType, detail }),
      keepalive: true,
    },
  ).catch(() => ({ ok: false }));
}

export async function getPlayerMatchResult(slug: string, token: string) {
  return readApiJson<PlayerMatchResultPayload>(
    `/matches/${encodeURIComponent(slug)}/players/${encodeURIComponent(token)}/result/`,
    { cache: "no-store" },
  );
}

export async function getPracticeOptions(playerName?: string) {
  const suffix = playerName ? `?playerName=${encodeURIComponent(playerName)}` : "";
  return readApiJson<PracticeOptionsPayload>(`/practice/options/${suffix}`, {
    cache: "no-store",
  });
}

export async function startPractice(input: { playerName: string; categoryId?: number | "" }) {
  return readApiJson<PracticeSessionPayload>("/practice/start/", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export async function getPracticeSession(sessionId: string) {
  return readApiJson<PracticeSessionPayload>(`/practice/${encodeURIComponent(sessionId)}/`, {
    cache: "no-store",
  });
}

export async function submitPracticeAnswer(sessionId: string, questionId: number, answer: string) {
  return readApiJson<PracticeAnswerResult>(
    `/practice/${encodeURIComponent(sessionId)}/answer/`,
    {
      method: "POST",
      body: JSON.stringify({ questionId, answer }),
    },
  );
}

export async function getPracticeHistory(playerName: string) {
  return readApiJson<PracticeHistoryPayload>(
    `/practice/history/?playerName=${encodeURIComponent(playerName)}`,
    { cache: "no-store" },
  );
}

export async function trackAdEvent(
  placementId: number,
  action: "impression" | "click",
  context: { matchId?: number; tournamentId?: number } = {},
) {
  return readApiJson<{ ok: boolean }>(
    "/ads/track/",
    {
      method: "POST",
      body: JSON.stringify({ placementId, action, ...context }),
      keepalive: true,
    },
  ).catch(() => ({ ok: false }));
}

export function backendUrl(path: string) {
  return `${apiBaseUrl()}${path}`;
}
