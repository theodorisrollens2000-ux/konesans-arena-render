import { Home, ListChecks, Medal, PlusCircle, UserCircle } from "lucide-react";
import Link from "next/link";

import { routes } from "@/lib/links";

const items = [
  { label: "Akèy", href: "/", icon: Home },
  { label: "Jwe", href: routes.play, icon: ListChecks },
  { label: "Top", href: routes.leaderboard, icon: Medal },
  { label: "Kreye", href: routes.createContest, icon: PlusCircle },
  { label: "Profil", href: routes.dashboard, icon: UserCircle },
];

export function BottomNav() {
  return (
    <nav className="fixed inset-x-3 bottom-3 z-50 rounded-2xl border border-white/10 bg-[#070817]/88 px-2 py-2 shadow-glass backdrop-blur-2xl lg:hidden">
      <div className="grid grid-cols-5 gap-1">
        {items.map((item) => {
          const Icon = item.icon;
          const className =
            "flex flex-col items-center justify-center gap-1 rounded-xl px-1 py-2 text-slate-300 transition hover:bg-violet-500/15 hover:text-white";

          return (
            <Link className={className} href={item.href} key={item.label}>
              <Icon className="h-5 w-5" />
              <span className="text-[0.68rem] font-bold">{item.label}</span>
            </Link>
          );
        })}
      </div>
    </nav>
  );
}
