export const DJANGO_BASE_URL =
  process.env.NEXT_PUBLIC_DJANGO_BASE_URL ?? "http://127.0.0.1:8000";

export const routes = {
  login: `/login`,
  register: `/register`,
  play: `/play`,
  createContest: `/app/matches/new`,
  tournaments: `/tournaments`,
  dashboard: `/app`,
  leaderboard: `/leaderboard`,
};
