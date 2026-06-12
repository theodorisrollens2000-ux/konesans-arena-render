import { Trophy } from "lucide-react";
import Link from "next/link";

export function Logo() {
  return (
    <Link className="flex items-center gap-3" href="/">
      <span className="grid h-11 w-11 place-items-center rounded-2xl border border-violet-400/45 bg-violet-500/10 text-gold shadow-glow">
        <Trophy className="h-6 w-6" />
      </span>
      <span className="leading-none">
        <span className="block text-sm font-black uppercase tracking-normal text-white dark:text-white">
          Konesans
        </span>
        <span className="block text-sm font-black uppercase tracking-normal text-gold">
          Arena
        </span>
      </span>
    </Link>
  );
}
