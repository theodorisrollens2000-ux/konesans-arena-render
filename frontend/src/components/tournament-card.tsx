import Link from "next/link";

import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { tournamentStatusVariant } from "@/lib/format";
import type { Tournament } from "@/lib/types";

export function TournamentCard({ tournament }: { tournament: Tournament }) {
  return (
    <Card className="group overflow-hidden transition duration-300 hover:-translate-y-1 hover:border-violet-400/50">
      <div
        className="relative h-36 bg-cover bg-center"
        style={{ backgroundImage: `url(${tournament.imageUrl})` }}
      >
        <div className="absolute inset-0 bg-gradient-to-b from-black/5 via-black/5 to-[#080916]" />
        <Badge
          className="absolute left-3 top-3"
          variant={tournamentStatusVariant(tournament.status)}
        >
          {tournament.statusLabel}
        </Badge>
      </div>

      <div className="space-y-4 p-4">
        <div>
          <h3 className="text-lg font-black leading-tight text-white">
            {tournament.title}
          </h3>
          <p className="mt-1 text-xs text-slate-400">
            Òganizatè: {tournament.organizer}
          </p>
        </div>

        <div className="grid grid-cols-2 gap-3 text-sm text-slate-200">
          <span>{tournament.entryFeeLabel}</span>
          <span>
            {tournament.participantCount} / {tournament.maxParticipants}
          </span>
        </div>

        <div className="flex flex-wrap gap-2 text-xs font-bold text-slate-200">
          {tournament.prizes.map((prize) => (
            <span key={prize.rank}>
              {prize.rank === 1 ? "1e" : prize.rank === 2 ? "2e" : "3e"}:{" "}
              {prize.label}
            </span>
          ))}
        </div>

        <p className="text-xs text-slate-400">
          {tournament.dateLabel} • {tournament.timeLabel}
        </p>

        <Button asChild className="w-full" size="sm">
          <Link href={`/tournaments/${tournament.slug}`}>{tournament.actionLabel}</Link>
        </Button>
      </div>
    </Card>
  );
}
