import { ArrowRight, CalendarClock, Filter, ShieldCheck, Trophy, Users } from "lucide-react";
import Link from "next/link";

import { Navbar } from "@/components/navbar";
import { TournamentCard } from "@/components/tournament-card";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { getTournaments } from "@/lib/api";
import { fallbackHome } from "@/lib/fallback-home";

export const dynamic = "force-dynamic";

const statusFilters = [
  { label: "Tout", href: "/tournaments", status: "" },
  { label: "Ouvè", href: "/tournaments?status=open", status: "open" },
  { label: "Ap vini", href: "/tournaments?status=upcoming", status: "upcoming" },
  { label: "Live", href: "/tournaments?status=in_progress", status: "in_progress" },
];

export default async function TournamentsPage({
  searchParams,
}: {
  searchParams: Promise<{ status?: string }>;
}) {
  const params = await searchParams;
  const payload = await getTournaments(params.status).catch(() => ({
    results: fallbackHome.tournaments,
  }));
  const tournaments = payload.results;
  const openCount = tournaments.filter((item) => item.status === "open").length;
  const totalParticipants = tournaments.reduce((sum, item) => sum + item.participantCount, 0);

  return (
    <main className="arena-shell min-h-screen text-white">
      <Navbar />
      <section className="container relative overflow-hidden py-12 sm:py-16">
        <div className="pointer-events-none absolute right-10 top-16 h-72 w-72 rounded-full bg-violet-600/20 blur-3xl" />
        <div className="relative grid gap-8 lg:grid-cols-[1fr_0.42fr] lg:items-end">
          <div>
            <Badge variant="default">Konpetisyon konesans</Badge>
            <h1 className="mt-5 max-w-3xl text-5xl font-black leading-tight sm:text-6xl">
              Chwazi yon tounwa ki matche ak nivo ou.
            </h1>
            <p className="mt-5 max-w-2xl text-lg leading-8 text-slate-300">
              Antre nan tounwa ki ouvè yo, swiv dat yo, epi prepare w pou
              genyen sou kapasite ou.
            </p>
          </div>

          <Card className="grid gap-4 p-5">
            <div className="flex items-center gap-3">
              <Trophy className="h-8 w-8 text-gold" />
              <div>
                <p className="text-2xl font-black text-white">{tournaments.length}</p>
                <p className="text-sm text-slate-400">Tounwa vizib</p>
              </div>
            </div>
            <div className="grid grid-cols-2 gap-3 text-sm">
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <ShieldCheck className="h-5 w-5 text-emerald-300" />
                <p className="mt-2 font-black text-white">{openCount}</p>
                <p className="text-slate-400">Ouvè</p>
              </div>
              <div className="rounded-2xl border border-white/10 bg-white/[0.045] p-4">
                <Users className="h-5 w-5 text-violet-300" />
                <p className="mt-2 font-black text-white">{totalParticipants}</p>
                <p className="text-slate-400">Patisipan</p>
              </div>
            </div>
          </Card>
        </div>
      </section>

      <section className="container pb-14">
        <div className="mb-6 flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div>
            <p className="text-sm font-black text-violet-300">Tounwa yo</p>
            <h2 className="mt-2 text-3xl font-black text-white">Tout konkou yo</h2>
          </div>
          <div className="flex flex-wrap gap-2">
            {statusFilters.map((filter) => (
              <Button
                asChild
                key={filter.href}
                size="sm"
                variant={(params.status ?? "") === filter.status ? "default" : "ghost"}
              >
                <Link href={filter.href}>
                  <Filter className="h-4 w-4" />
                  {filter.label}
                </Link>
              </Button>
            ))}
          </div>
        </div>

        {tournaments.length ? (
          <div className="grid gap-5 sm:grid-cols-2 xl:grid-cols-4">
            {tournaments.map((tournament) => (
              <TournamentCard key={tournament.id} tournament={tournament} />
            ))}
          </div>
        ) : (
          <Card className="p-8 text-center">
            <CalendarClock className="mx-auto h-10 w-10 text-violet-300" />
            <h3 className="mt-4 text-2xl font-black text-white">
              Pa gen tounwa nan filtè sa a.
            </h3>
            <p className="mt-2 text-slate-400">Retounen sou tout tounwa yo pou wè lòt opsyon.</p>
            <Button asChild className="mt-5">
              <Link href="/tournaments">
                Wè tout <ArrowRight className="h-4 w-4" />
              </Link>
            </Button>
          </Card>
        )}
      </section>
    </main>
  );
}
