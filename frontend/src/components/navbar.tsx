"use client";

import { Menu, X } from "lucide-react";
import Link from "next/link";
import { useState } from "react";

import { Logo } from "@/components/logo";
import { ThemeToggle } from "@/components/theme-toggle";
import { Button } from "@/components/ui/button";
import { routes } from "@/lib/links";
import { cn } from "@/lib/utils";

const navItems = [
  { label: "Akèy", href: "/" },
  { label: "Jwe", href: routes.play },
  { label: "Tounwa", href: routes.tournaments },
  { label: "Kijan li mache", href: "/#how" },
  { label: "Pou òganizatè", href: "/#organizers" },
];

export function Navbar() {
  const [open, setOpen] = useState(false);

  return (
    <header className="sticky top-0 z-50 border-b border-white/10 bg-[#050614]/78 backdrop-blur-2xl">
      <div className="container flex h-20 items-center justify-between gap-4">
        <Logo />

        <nav className="hidden items-center gap-1 lg:flex">
          {navItems.map((item) => (
            <Link
              className="rounded-xl px-4 py-2 text-sm font-bold text-slate-300 transition hover:bg-violet-500/10 hover:text-white"
              href={item.href}
              key={item.label}
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          <ThemeToggle />
          <Button asChild variant="ghost">
            <a href={routes.login}>Konekte</a>
          </Button>
          <Button asChild>
            <a href={routes.register}>Kreye kont</a>
          </Button>
        </div>

        <div className="flex items-center gap-2 lg:hidden">
          <Button asChild size="sm">
            <a href={routes.register}>Kreye kont</a>
          </Button>
          <Button
            aria-label="Louvri meni"
            size="icon"
            variant="ghost"
            onClick={() => setOpen((value) => !value)}
          >
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
          </Button>
        </div>
      </div>

      <div
        className={cn(
          "grid overflow-hidden border-t border-white/10 transition-all duration-300 lg:hidden",
          open ? "grid-rows-[1fr]" : "grid-rows-[0fr]",
        )}
      >
        <div className="min-h-0">
          <nav className="container flex flex-col gap-2 py-4">
            {navItems.map((item) => (
              <Link
                className="rounded-xl px-3 py-3 text-sm font-bold text-slate-200 hover:bg-violet-500/10"
                href={item.href}
                key={item.label}
                onClick={() => setOpen(false)}
              >
                {item.label}
              </Link>
            ))}
            <div className="mt-2 flex items-center gap-2">
              <Button asChild className="flex-1" variant="ghost">
                <a href={routes.login}>Konekte</a>
              </Button>
              <ThemeToggle />
            </div>
          </nav>
        </div>
      </div>
    </header>
  );
}
