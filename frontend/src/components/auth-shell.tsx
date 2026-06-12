import type { PropsWithChildren } from "react";

import { Logo } from "@/components/logo";

export function AuthShell({
  children,
  title,
  subtitle,
}: PropsWithChildren<{ title: string; subtitle: string }>) {
  return (
    <main className="arena-shell grid min-h-screen place-items-center px-4 py-10 text-white">
      <div className="pointer-events-none fixed left-10 top-10 h-64 w-64 rounded-full bg-violet-600/20 blur-3xl" />
      <div className="pointer-events-none fixed bottom-20 right-10 h-72 w-72 rounded-full bg-gold/10 blur-3xl" />

      <section className="relative w-full max-w-md">
        <div className="mb-8 flex justify-center">
          <Logo />
        </div>
        <div className="glass-panel rounded-3xl p-6 sm:p-8">
          <div className="mb-8">
            <p className="text-sm font-black text-violet-300">Konesans Arena</p>
            <h1 className="mt-2 text-3xl font-black text-white">{title}</h1>
            <p className="mt-2 text-sm leading-6 text-slate-400">{subtitle}</p>
          </div>
          {children}
        </div>
      </section>
    </main>
  );
}
