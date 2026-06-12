"use client";

import type {
  CeoDashboardPayload,
  CeoMatch,
  CeoPaymentItem,
  CeoSponsor,
  CreateMatchInput,
  CreateMatchPayload,
  DashboardPayload,
  ManagedMatchPayload,
  MatchCreateOptions,
  MatchParticipant,
  QuestionAssistantPayload,
  User,
} from "@/lib/types";

const PUBLIC_API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000/api";

function apiBaseUrl() {
  return PUBLIC_API_BASE_URL;
}

const ACCESS_KEY = "konesans_access_token";
const REFRESH_KEY = "konesans_refresh_token";
const USER_KEY = "konesans_user";

export type AuthPayload = {
  access: string;
  refresh: string;
  user: User;
};

type Credentials = {
  username: string;
  password: string;
};

type RegisterInput = Credentials & {
  password2: string;
  phone?: string;
  email?: string;
};

async function authRequest<T>(path: string, body?: unknown, accessToken?: string) {
  const response = await fetch(`${apiBaseUrl()}${path}`, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      ...(accessToken ? { Authorization: `Bearer ${accessToken}` } : {}),
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = (await response.json().catch(() => ({}))) as T & {
    detail?: string;
  };

  if (!response.ok) {
    if (response.status === 401 || response.status === 403) {
      clearAuth();
    }
    throw new Error(payload.detail ?? "Gen yon erè. Eseye ankò.");
  }

  return payload as T;
}

async function staffRequest<T>(path: string, body?: unknown) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  const response = await fetch(`${apiBaseUrl()}${path}`, {
    method: body ? "POST" : "GET",
    headers: {
      "Content-Type": "application/json",
      Authorization: `Bearer ${access}`,
    },
    body: body ? JSON.stringify(body) : undefined,
  });
  const payload = (await response.json().catch(() => ({}))) as T & {
    detail?: string;
  };

  if (!response.ok) {
    if (response.status === 401) {
      clearAuth();
    }
    throw new Error(payload.detail ?? "Aksyon internal la pa pase.");
  }

  return payload as T;
}

export function saveAuth(payload: AuthPayload) {
  localStorage.setItem(ACCESS_KEY, payload.access);
  localStorage.setItem(REFRESH_KEY, payload.refresh);
  localStorage.setItem(USER_KEY, JSON.stringify(payload.user));
}

export function clearAuth() {
  localStorage.removeItem(ACCESS_KEY);
  localStorage.removeItem(REFRESH_KEY);
  localStorage.removeItem(USER_KEY);
}

export function getAccessToken() {
  return localStorage.getItem(ACCESS_KEY);
}

export function getRefreshToken() {
  return localStorage.getItem(REFRESH_KEY);
}

export function getStoredUser(): User | null {
  const raw = localStorage.getItem(USER_KEY);
  if (!raw) return null;

  try {
    return JSON.parse(raw) as User;
  } catch {
    clearAuth();
    return null;
  }
}

export async function loginUser(input: Credentials) {
  const payload = await authRequest<AuthPayload>("/auth/login/", input);
  saveAuth(payload);
  return payload;
}

export async function registerUser(input: RegisterInput) {
  const payload = await authRequest<AuthPayload>("/auth/register/", input);
  saveAuth(payload);
  return payload;
}

export async function getMe() {
  const access = getAccessToken();
  if (!access) return null;

  const payload = await authRequest<{ user: User }>("/auth/me/", undefined, access);
  localStorage.setItem(USER_KEY, JSON.stringify(payload.user));
  return payload.user;
}

export async function getDashboardData() {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<DashboardPayload>("/dashboard/", undefined, access);
}

export async function getMatchCreateOptions() {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<MatchCreateOptions>("/matches/options/", undefined, access);
}

export async function generateMatchQuestions(input: {
  topic: string;
  categoryId?: number | "";
  count: number;
  level: "mixed" | "easy" | "hard";
}) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<QuestionAssistantPayload>("/matches/question-assistant/", input, access);
}

export async function createMatch(input: CreateMatchInput) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<CreateMatchPayload>("/matches/", input, access);
}

export async function getManagedMatch(slug: string) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<ManagedMatchPayload>(`/matches/${slug}/manage/`, undefined, access);
}

export async function updateMatchParticipant(
  slug: string,
  participantId: number,
  action: "approve" | "reject",
) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<{ participant: MatchParticipant }>(
    `/matches/${slug}/participants/${participantId}/`,
    { action },
    access,
  );
}

export async function launchManagedMatch(slug: string) {
  const access = getAccessToken();
  if (!access) {
    throw new Error("Ou bezwen konekte avan.");
  }

  return authRequest<ManagedMatchPayload>(`/matches/${slug}/launch/`, {}, access);
}

export async function getCeoDashboard() {
  return staffRequest<CeoDashboardPayload>("/ceo/dashboard/");
}

export async function updateCeoPayment(
  item: Pick<CeoPaymentItem, "source" | "id">,
  action: "verify" | "reject",
) {
  return staffRequest<{ item: CeoPaymentItem }>(
    `/ceo/payments/${item.source}/${item.id}/`,
    { action },
  );
}

export async function updateCeoMatch(slug: string, action: "cancel" | "complete" | "reopen") {
  return staffRequest<{ match: CeoMatch }>(`/ceo/matches/${slug}/`, { action });
}

export async function updateCeoSponsor(sponsorId: number, action: "activate" | "pause") {
  return staffRequest<{ sponsor: CeoSponsor }>(`/ceo/sponsors/${sponsorId}/`, { action });
}

export async function logoutUser() {
  const refresh = getRefreshToken();
  try {
    if (refresh) {
      await authRequest("/auth/logout/", { refresh });
    }
  } finally {
    clearAuth();
  }
}
