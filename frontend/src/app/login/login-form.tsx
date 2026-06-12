"use client";

import { Eye, EyeOff, KeyRound, Loader2, UserCircle } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import type { FormEvent } from "react";
import { useRef, useState } from "react";

import { Button } from "@/components/ui/button";
import { loginUser } from "@/lib/auth";

export function LoginForm() {
  const router = useRouter();
  const params = useSearchParams();
  const next = params.get("next");
  const registerHref = next ? `/register?next=${encodeURIComponent(next)}` : "/register";
  const formRef = useRef<HTMLFormElement>(null);
  const [showPassword, setShowPassword] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  async function submitLogin() {
    const form = formRef.current;
    if (!form) return;
    const data = new FormData(form);
    const username = String(data.get("username") ?? "").trim();
    const password = String(data.get("password") ?? "");

    setLoading(true);
    setError("");

    try {
      await loginUser({ username, password });
      router.push(next ?? "/app");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Koneksyon an pa reyisi.");
    } finally {
      setLoading(false);
    }
  }

  function onSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    void submitLogin();
  }

  return (
    <form className="space-y-5" onSubmit={onSubmit} ref={formRef}>
      <label className="block">
        <span className="mb-2 block text-sm font-bold text-slate-300">
          Non itilizatè
        </span>
        <span className="flex h-14 items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.055] px-4 focus-within:border-violet-400/70">
          <UserCircle className="h-5 w-5 text-violet-300" />
          <input
            autoComplete="username"
            className="h-14 min-w-0 flex-1 bg-transparent text-white outline-none placeholder:text-slate-500"
            name="username"
            placeholder="Non itilizatè"
            required
          />
        </span>
      </label>

      <label className="block">
        <span className="mb-2 block text-sm font-bold text-slate-300">Modpas</span>
        <span className="flex h-14 items-center gap-3 rounded-2xl border border-white/10 bg-white/[0.055] px-4 focus-within:border-violet-400/70">
          <KeyRound className="h-5 w-5 text-violet-300" />
          <input
            autoComplete="current-password"
            className="h-14 min-w-0 flex-1 bg-transparent text-white outline-none placeholder:text-slate-500"
            name="password"
            placeholder="Modpas"
            required
            type={showPassword ? "text" : "password"}
          />
          <button
            aria-label="Montre modpas"
            className="text-slate-400 transition hover:text-white"
            onClick={() => setShowPassword((value) => !value)}
            type="button"
          >
            {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
          </button>
        </span>
      </label>

      {error && (
        <div className="rounded-2xl border border-red-400/25 bg-red-500/10 px-4 py-3 text-sm font-bold text-red-100">
          {error}
        </div>
      )}

      <Button
        className="w-full"
        data-testid="login-submit"
        disabled={loading}
        onClick={() => void submitLogin()}
        size="lg"
        type="button"
      >
        {loading ? <Loader2 className="h-5 w-5 animate-spin" /> : null}
        Konekte
      </Button>

      <p className="text-center text-sm text-slate-400">
        Pa gen kont?{" "}
        <Link className="font-black text-violet-300 hover:text-white" href={registerHref}>
          Kreye kont
        </Link>
      </p>
    </form>
  );
}
