"use client";

import {
  Activity,
  AlertTriangle,
  ArrowUpRight,
  BadgeDollarSign,
  Banknote,
  Bot,
  BellRing,
  BriefcaseBusiness,
  CalendarClock,
  CheckCircle2,
  ChevronRight,
  ClipboardList,
  CreditCard,
  Crown,
  DatabaseZap,
  EyeOff,
  FileWarning,
  Flag,
  Gauge,
  Landmark,
  LayoutDashboard,
  LineChart,
  ListChecks,
  Loader2,
  LockKeyhole,
  LogOut,
  Medal,
  Megaphone,
  PauseCircle,
  ReceiptText,
  RadioTower,
  RefreshCw,
  Scale,
  ServerCog,
  ShieldAlert,
  ShieldCheck,
  Smartphone,
  Sparkles,
  Trophy,
  Users,
  Wallet,
  WalletCards,
  XCircle,
  type LucideIcon,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState } from "react";

import { Logo } from "@/components/logo";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import {
  getCeoDashboard,
  getMe,
  logoutUser,
  updateCeoMatch,
  updateCeoPayment,
  updateCeoSponsor,
} from "@/lib/auth";
import { formatShortDate, matchStatusVariant } from "@/lib/format";
import type {
  CeoDashboardPayload,
  CeoDispute,
  CeoMatch,
  CeoOrganizer,
  CeoPaymentItem,
  CeoSponsor,
  CeoStat,
  CeoTransaction,
  User,
} from "@/lib/types";
import { cn } from "@/lib/utils";

const iconMap: Record<string, LucideIcon> = {
  Activity,
  BadgeDollarSign,
  Banknote,
  BriefcaseBusiness,
  Medal,
  RadioTower,
  ShieldAlert,
  Users,
  WalletCards,
};

const navItems = [
  { label: "Overview", href: "#overview", icon: LayoutDashboard },
  { label: "Finance", href: "#finance", icon: Landmark },
  { label: "Match ops", href: "#matches", icon: RadioTower },
  { label: "Sekirite", href: "#security", icon: ShieldAlert },
  { label: "Transactions", href: "#transactions", icon: ReceiptText },
  { label: "Support", href: "#support", icon: FileWarning },
  { label: "Contenu", href: "#content", icon: DatabaseZap },
  { label: "Sponsors", href: "#growth", icon: Megaphone },
  { label: "Audit", href: "#audit", icon: ListChecks },
];

function toneClass(tone: CeoStat["tone"]) {
  if (tone === "gold") return "border-gold/20 bg-gold/12 text-gold shadow-[0_0_28px_rgba(249,200,70,0.12)]";
  if (tone === "green") {
    return "border-emerald-400/20 bg-emerald-500/12 text-emerald-200 shadow-[0_0_28px_rgba(16,185,129,0.10)]";
  }
  if (tone === "red") return "border-red-400/20 bg-red-500/12 text-red-100 shadow-[0_0_28px_rgba(239,68,68,0.12)]";
  return "border-violet-300/20 bg-violet-500/12 text-violet-100 shadow-[0_0_28px_rgba(139,92,246,0.12)]";
}

function glassTileClass() {
  return "rounded-2xl border border-white/10 bg-white/[0.045] shadow-[inset_0_1px_0_rgba(255,255,255,0.05)]";
}

function percent(value: number, total: number) {
  if (!total) return 0;
  return Math.max(0, Math.min(100, Math.round((value / total) * 100)));
}

function compactStatusVariant(statusValue: string) {
  if (["verified", "paid", "approved", "active", "sent", "resolved", "distributed"].includes(statusValue)) {
    return "success";
  }
  if (["pending", "processing", "reviewing", "locked"].includes(statusValue)) return "gold";
  if (["failed", "rejected", "cancelled", "disputed", "frozen"].includes(statusValue)) return "live";
  return "muted";
}

function FieldCard({
  label,
  value,
  helper,
  icon: Icon,
  tone = "violet",
}: {
  label: string;
  value: string | number;
  helper?: string;
  icon: LucideIcon;
  tone?: "violet" | "gold" | "green" | "red";
}) {
  return (
    <div className={cn(glassTileClass(), "p-4")}>
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.16em] text-slate-500">{label}</p>
          <p className="mt-2 text-2xl font-black text-white">{value}</p>
        </div>
        <div className={cn("grid h-10 w-10 place-items-center rounded-2xl border", toneClass(tone))}>
          <Icon className="h-5 w-5" />
        </div>
      </div>
      {helper ? <p className="mt-2 text-xs leading-5 text-slate-500">{helper}</p> : null}
    </div>
  );
}

function SectionHeader({
  eyebrow,
  title,
  icon: Icon,
  action,
}: {
  eyebrow: string;
  title: string;
  icon: LucideIcon;
  action?: React.ReactNode;
}) {
  return (
    <div className="flex flex-wrap items-center justify-between gap-4">
      <div className="flex min-w-0 items-center gap-3">
        <div className="grid h-11 w-11 shrink-0 place-items-center rounded-2xl border border-violet-300/20 bg-violet-500/12 text-violet-100">
          <Icon className="h-5 w-5" />
        </div>
        <div className="min-w-0">
          <p className="text-xs font-black uppercase tracking-[0.2em] text-violet-300">{eyebrow}</p>
          <h2 className="mt-1 text-xl font-black text-white sm:text-2xl">{title}</h2>
        </div>
      </div>
      {action}
    </div>
  );
}

function StatCard({ stat, compact = false }: { stat: CeoStat; compact?: boolean }) {
  const Icon = iconMap[stat.icon] ?? Activity;
  return (
    <div className={cn(glassTileClass(), "group relative overflow-hidden p-4 transition hover:-translate-y-0.5 hover:border-violet-300/30", compact && "p-3")}>
      <div className="absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-white/20 to-transparent" />
      <div className="flex items-start justify-between gap-3">
        <div className={cn("grid h-11 w-11 place-items-center rounded-2xl border", toneClass(stat.tone), compact && "h-9 w-9 rounded-xl")}>
          <Icon className={cn("h-5 w-5", compact && "h-4 w-4")} />
        </div>
        <ArrowUpRight className="h-4 w-4 text-slate-600 transition group-hover:text-violet-200" />
      </div>
      <p className={cn("mt-5 text-3xl font-black leading-none text-white", compact && "mt-3 text-2xl")}>{stat.valueLabel}</p>
      <p className="mt-2 text-sm font-medium text-slate-400">{stat.label}</p>
    </div>
  );
}

function MetricLine({
  label,
  value,
  helper,
  progress,
  tone = "violet",
}: {
  label: string;
  value: string;
  helper?: string;
  progress?: number;
  tone?: "violet" | "gold" | "green" | "red";
}) {
  const bar =
    tone === "gold"
      ? "bg-gold"
      : tone === "green"
        ? "bg-emerald-400"
        : tone === "red"
          ? "bg-red-400"
          : "bg-violet-400";

  return (
    <div className={cn(glassTileClass(), "p-4")}>
      <div className="flex items-start justify-between gap-4">
        <div>
          <p className="text-sm font-bold text-white">{label}</p>
          {helper ? <p className="mt-1 text-xs text-slate-500">{helper}</p> : null}
        </div>
        <p className="text-right text-lg font-black text-white">{value}</p>
      </div>
      {typeof progress === "number" ? (
        <div className="mt-4 h-2 overflow-hidden rounded-full bg-white/8">
          <div className={cn("h-full rounded-full", bar)} style={{ width: `${progress}%` }} />
        </div>
      ) : null}
    </div>
  );
}

function Sidebar({ user }: { user: User | CeoDashboardPayload["user"] }) {
  return (
    <aside className="hidden h-screen w-72 shrink-0 border-r border-white/10 bg-[#060817]/82 px-5 py-6 backdrop-blur-2xl xl:sticky xl:top-0 xl:block">
      <Logo />
      <div className="mt-8 rounded-3xl border border-violet-300/16 bg-violet-500/10 p-4">
        <div className="flex items-center gap-3">
          <div className="grid h-11 w-11 place-items-center rounded-2xl bg-gold/15 text-gold">
            <Crown className="h-5 w-5" />
          </div>
          <div className="min-w-0">
            <p className="truncate text-sm font-black text-white">{user.username}</p>
            <p className="text-xs text-slate-400">CEO / Staff only</p>
          </div>
        </div>
        <div className="mt-4 flex items-center gap-2 text-xs font-bold text-emerald-200">
          <span className="h-2 w-2 rounded-full bg-emerald-400 shadow-[0_0_14px_rgba(52,211,153,0.8)]" />
          Console izole
        </div>
      </div>
      <nav className="mt-8 space-y-1">
        {navItems.map(({ label, href, icon: Icon }) => (
          <a
            className="flex items-center justify-between rounded-2xl px-4 py-3 text-sm font-bold text-slate-400 transition hover:bg-white/[0.055] hover:text-white"
            href={href}
            key={href}
          >
            <span className="flex items-center gap-3">
              <Icon className="h-4 w-4" />
              {label}
            </span>
            <ChevronRight className="h-4 w-4 opacity-35" />
          </a>
        ))}
      </nav>
      <div className="mt-8 rounded-3xl border border-white/10 bg-white/[0.035] p-4">
        <div className="flex items-center gap-2 text-sm font-black text-white">
          <EyeOff className="h-4 w-4 text-violet-300" />
          Pa piblik
        </div>
        <p className="mt-2 text-xs leading-5 text-slate-500">
          Pa gen bouton, nav, footer, oswa link piblik ki mennen sou console sa a.
        </p>
      </div>
    </aside>
  );
}

function TopBar({
  data,
  onRefresh,
  onLogout,
  refreshing,
}: {
  data: CeoDashboardPayload;
  onRefresh: () => void;
  onLogout: () => void;
  refreshing: boolean;
}) {
  return (
    <header className="sticky top-0 z-30 -mx-4 border-b border-white/10 bg-[#050614]/78 px-4 py-4 backdrop-blur-2xl sm:-mx-6 sm:px-6 xl:mx-0 xl:px-0">
      <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4">
        <div className="xl:hidden">
          <Logo />
        </div>
        <div className="hidden xl:block">
          <p className="text-xs font-black uppercase tracking-[0.24em] text-violet-300">Konesans Arena</p>
          <p className="mt-1 text-sm text-slate-500">Platform control room</p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="gold">CEO Console</Badge>
          <Badge variant={data.system.staffOnlyApi ? "success" : "live"}>
            {data.system.staffOnlyApi ? "Staff API aktif" : "Tcheke API"}
          </Badge>
          <Button size="sm" variant="ghost" onClick={onRefresh}>
            {refreshing ? <Loader2 className="h-4 w-4 animate-spin" /> : <RefreshCw className="h-4 w-4" />}
            Sync
          </Button>
          <Button size="sm" variant="ghost" onClick={onLogout}>
            <LogOut className="h-4 w-4" />
            Dekonekte
          </Button>
        </div>
      </div>
    </header>
  );
}

function HeroControl({ data }: { data: CeoDashboardPayload }) {
  const liveMatches = data.matches.filter((match) => ["open", "live", "in_progress"].includes(match.status)).length;
  const readyCategories = data.categories.filter((category) => category.readyForPractice).length;
  const readyProgress = percent(readyCategories, data.categories.length);
  const paidProgress = percent(data.operations.approvedParticipants, data.operations.totalParticipants);

  return (
    <section className="grid gap-5 lg:grid-cols-[1.4fr_0.8fr]" id="overview">
      <Card className="relative overflow-hidden p-6 sm:p-7">
        <div className="absolute -right-24 -top-24 h-64 w-64 rounded-full bg-violet-500/20 blur-3xl" />
        <div className="absolute bottom-0 left-12 h-px w-72 bg-gradient-to-r from-violet-300/0 via-violet-300/45 to-violet-300/0" />
        <div className="relative">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="gold">Internal only</Badge>
            <Badge variant="muted">{data.system.frontendRoute}</Badge>
          </div>
          <h1 className="mt-6 max-w-3xl text-4xl font-black leading-tight text-white sm:text-5xl">
            Table de bord CEO pou jere tout Konesans Arena.
          </h1>
          <p className="mt-4 max-w-2xl text-base leading-7 text-slate-400">
            Gade sante platfòm nan, valide peman, kontwole match yo, swiv risk, sponsor, plan, ak audit san sa pa parèt sou pati piblik la.
          </p>
          <div className="mt-6 grid gap-3 sm:grid-cols-3">
            <MetricLine
              helper={`${data.operations.completedMatches} fini sou ${data.operations.totalMatches}`}
              label="Match live/resan"
              progress={percent(liveMatches, Math.max(data.matches.length, 1))}
              value={`${liveMatches}`}
            />
            <MetricLine
              helper={`${data.operations.approvedParticipants}/${data.operations.totalParticipants} patisipan`}
              label="Patisipan verifye"
              progress={paidProgress}
              tone="green"
              value={`${paidProgress}%`}
            />
            <MetricLine
              helper={`${readyCategories}/${data.categories.length} kategori pare`}
              label="Bank kesyon"
              progress={readyProgress}
              tone="gold"
              value={`${readyProgress}%`}
            />
          </div>
        </div>
      </Card>

      <Card className="p-6 sm:p-7">
        <SectionHeader eyebrow="Control status" icon={ShieldCheck} title="Izolasyon" />
        <div className="mt-5 space-y-3">
          <div className="flex items-center justify-between rounded-2xl border border-emerald-400/16 bg-emerald-500/10 px-4 py-3">
            <span className="text-sm font-bold text-emerald-100">API staff-only</span>
            <CheckCircle2 className="h-5 w-5 text-emerald-300" />
          </div>
          <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3">
            <span className="text-sm text-slate-300">Navigation piblik</span>
            <Badge variant="muted">{data.system.publicNavigation}</Badge>
          </div>
          <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3">
            <span className="text-sm text-slate-300">Dènye sync</span>
            <span className="text-sm font-black text-white">{formatShortDate(data.generatedAt, true)}</span>
          </div>
          <div className="rounded-2xl border border-violet-300/15 bg-violet-500/10 p-4 text-sm leading-6 text-slate-300">
            <span className="font-black text-violet-200">Règ:</span> console sa a pa dwe sèvi kòm paj piblik. Li la pou kontwòl, ajisteman, ak validasyon.
          </div>
        </div>
      </Card>
    </section>
  );
}

function StatsGrid({ stats }: { stats: CeoStat[] }) {
  const primary = stats.slice(0, 4);
  const secondary = stats.slice(4);

  return (
    <section className="grid gap-4">
      <div className="grid gap-4 md:grid-cols-2 2xl:grid-cols-4">
        {primary.map((stat) => (
          <StatCard key={stat.label} stat={stat} />
        ))}
      </div>
      {secondary.length ? (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-4">
          {secondary.map((stat) => (
            <StatCard compact key={stat.label} stat={stat} />
          ))}
        </div>
      ) : null}
    </section>
  );
}

function TodayAndSystemPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <section className="grid gap-6 xl:grid-cols-[1.2fr_0.8fr]">
      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="gold">{data.today.paymentsTotalLabel} jodi a</Badge>}
          eyebrow="Aujourd'hui"
          icon={CalendarClock}
          title="Aktivite jodi a"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2 2xl:grid-cols-5">
          <FieldCard helper="Nouvo comptes sou platform nan" icon={Users} label="New users" value={data.today.newUsers} />
          <FieldCard helper="Antre nan match/salon ofisyèl" icon={Medal} label="Patisipan" tone="gold" value={data.today.newParticipants} />
          <FieldCard helper={data.today.paymentsTotalLabel} icon={CreditCard} label="Peman" tone="green" value={data.today.payments} />
          <FieldCard helper="Sortie paj, refresh, replay, focus loss" icon={ShieldAlert} label="Security" tone={data.today.securityEvents ? "red" : "green"} value={data.today.securityEvents} />
          <FieldCard helper="Kesyon oswa règ jenere pa AI" icon={Bot} label="AI logs" value={data.today.aiGenerations} />
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader eyebrow="System" icon={ServerCog} title="Config & santé" />
        <div className="mt-5 grid gap-3">
          <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3">
            <span className="text-sm text-slate-300">Environment</span>
            <Badge variant={data.system.debug ? "gold" : "success"}>{data.system.environment}</Badge>
          </div>
          <div className="flex items-center justify-between rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3">
            <span className="text-sm text-slate-300">DEBUG</span>
            <Badge variant={data.system.debug ? "live" : "success"}>{data.system.debug ? "True" : "False"}</Badge>
          </div>
          <div className="rounded-2xl border border-white/10 bg-white/[0.035] px-4 py-3">
            <p className="text-sm text-slate-300">Static / media</p>
            <p className="mt-1 font-mono text-xs text-slate-500">
              {data.system.staticUrl} · {data.system.mediaUrl}
            </p>
          </div>
        </div>
      </Card>
    </section>
  );
}

function MoneyOpsPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <section className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]">
      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="muted">{data.moneyOps.transactions} transactions</Badge>}
          eyebrow="Money ops"
          icon={ReceiptText}
          title="Ledger, wallets, prize pools"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <FieldCard helper="Tout transactions suivies" icon={ReceiptText} label="Transactions" value={data.moneyOps.transactionsTotalLabel} />
          <FieldCard helper="Transactions verifye" icon={CheckCircle2} label="Verified" tone="green" value={data.moneyOps.verifiedTransactionsTotalLabel} />
          <FieldCard helper="Pending + processing" icon={CalendarClock} label="Pending tx" tone="gold" value={data.moneyOps.pendingTransactionsTotalLabel} />
          <FieldCard helper="Mwa aktyèl la" icon={LineChart} label="Mois en cours" value={data.moneyOps.monthTransactionsTotalLabel} />
          <FieldCard helper={`${data.moneyOps.wallets} wallets · ${data.moneyOps.frozenWallets} frozen`} icon={Wallet} label="Wallet balance" tone="green" value={data.moneyOps.walletBalanceTotalLabel} />
          <FieldCard helper={`${data.moneyOps.lockedPrizePools} locked · ${data.moneyOps.distributedPrizePools} distributed`} icon={Trophy} label="Prize pools" tone="gold" value={data.moneyOps.prizePoolTotalLabel} />
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="gold">{data.moneyOps.pendingDistributions} pending prizes</Badge>}
          eyebrow="Revenue split"
          icon={Scale}
          title="Distribisyon lajan"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <MetricLine helper="Frais platfòm soti nan prize pool yo" label="Platform fees" tone="green" value={data.finance.platformFeesTotalLabel} />
          <MetricLine helper="Gayan ki deja approved/paid" label="Prize distributed" tone="gold" value={data.finance.prizeDistributedTotalLabel} />
          <MetricLine helper="Òganizatè ki poko resevwa payout" label="Payouts pending" value={`${data.finance.pendingPayouts}`} />
          <MetricLine helper="Retrait wallet ap tann" label="Withdrawals pending" tone="red" value={`${data.finance.pendingWithdrawals}`} />
          <MetricLine helper="Refunds ouvè" label="Refunds pending" tone="red" value={`${data.finance.pendingRefunds}`} />
          <MetricLine helper="Sponsor campaign budgets" label="Sponsor budget" tone="gold" value={data.growth.sponsorBudgetTotalLabel} />
        </div>
      </Card>
    </section>
  );
}

function TransactionsPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <Card className="p-5 sm:p-6" id="transactions">
      <SectionHeader
        action={<Badge variant="muted">{data.transactions.length} resan</Badge>}
        eyebrow="Transactions"
        icon={ReceiptText}
        title="Transactions resan yo"
      />
      <div className="mt-5 overflow-hidden rounded-2xl border border-white/10">
        {data.transactions.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[920px] text-left text-sm">
              <thead className="bg-white/[0.04] text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Owner</th>
                  <th className="px-4 py-3">Target</th>
                  <th className="px-4 py-3">Provider</th>
                  <th className="px-4 py-3">Montant</th>
                  <th className="px-4 py-3">Fee</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Date</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {data.transactions.map((item: CeoTransaction) => (
                  <tr className="bg-white/[0.018] transition hover:bg-violet-500/8" key={item.id}>
                    <td className="px-4 py-4">
                      <p className="font-black text-white">{item.typeLabel}</p>
                      <p className="mt-1 font-mono text-xs text-slate-500">{item.reference || "—"}</p>
                    </td>
                    <td className="px-4 py-4 text-slate-300">{item.owner}</td>
                    <td className="max-w-[240px] truncate px-4 py-4 text-slate-300">{item.target}</td>
                    <td className="px-4 py-4 uppercase text-slate-400">{item.provider}</td>
                    <td className="px-4 py-4 font-black text-gold">{item.amountLabel}</td>
                    <td className="px-4 py-4 text-slate-300">{item.feeAmountLabel}</td>
                    <td className="px-4 py-4">
                      <Badge variant={compactStatusVariant(item.status)}>{item.statusLabel}</Badge>
                    </td>
                    <td className="px-4 py-4 text-slate-400">{formatShortDate(item.createdAt, true)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="p-6 text-sm text-slate-400">Pa gen transactions ankò.</div>
        )}
      </div>
    </Card>
  );
}

function FinancePanel({ data }: { data: CeoDashboardPayload }) {
  const rows = [
    ["Peman verifye", data.finance.verifiedPaymentsTotalLabel, "Lajan antre pou salon/match"],
    ["Kredi verifye", data.finance.verifiedCreditTotalLabel, "Acha pak òganizatè yo"],
    ["Frais platfòm", data.finance.platformFeesTotalLabel, "Revni net platfòm nan"],
    ["Prim distribiye", data.finance.prizeDistributedTotalLabel, "Lajan ki soti bay gayan yo"],
  ];

  return (
    <Card className="p-5 sm:p-6" id="finance">
      <SectionHeader
        action={<Badge variant="muted">{data.finance.ledgerEntries} ledger entries</Badge>}
        eyebrow="Finance"
        icon={Banknote}
        title="Kontwòl lajan"
      />
      <div className="mt-5 grid gap-3 md:grid-cols-2">
        {rows.map(([label, value, helper], index) => (
          <div className={cn(glassTileClass(), "p-4", index === 2 && "border-gold/20 bg-gold/10")} key={label}>
            <p className="text-sm text-slate-400">{label}</p>
            <p className={cn("mt-2 text-2xl font-black text-white", index === 2 && "text-gold")}>{value}</p>
            <p className="mt-1 text-xs text-slate-500">{helper}</p>
          </div>
        ))}
      </div>
      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        <MetricLine label="Payout ap tann" tone="gold" value={`${data.finance.pendingPayouts}`} />
        <MetricLine label="Retrait ap tann" value={`${data.finance.pendingWithdrawals}`} />
        <MetricLine label="Refund ap tann" tone="red" value={`${data.finance.pendingRefunds}`} />
      </div>
    </Card>
  );
}

function PaymentQueue({
  items,
  onAction,
  busyKey,
}: {
  items: CeoPaymentItem[];
  onAction: (item: CeoPaymentItem, action: "verify" | "reject") => void;
  busyKey: string;
}) {
  return (
    <Card className="p-5 sm:p-6">
      <SectionHeader
        action={<Badge variant={items.length ? "gold" : "success"}>{items.length} pending</Badge>}
        eyebrow="Validation"
        icon={WalletCards}
        title="Peman pou verifye"
      />
      <div className="mt-5 overflow-hidden rounded-2xl border border-white/10">
        {items.length ? (
          <div className="overflow-x-auto">
            <table className="w-full min-w-[760px] text-left text-sm">
              <thead className="bg-white/[0.04] text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">Source</th>
                  <th className="px-4 py-3">Owner</th>
                  <th className="px-4 py-3">Montan</th>
                  <th className="px-4 py-3">Metòd</th>
                  <th className="px-4 py-3">Ref</th>
                  <th className="px-4 py-3 text-right">Aksyon</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {items.map((item) => {
                  const key = `${item.source}-${item.id}`;
                  return (
                    <tr className="bg-white/[0.018] transition hover:bg-violet-500/8" key={key}>
                      <td className="px-4 py-4">
                        <p className="font-black text-white">{item.title}</p>
                        <p className="mt-1 text-xs text-slate-500">{item.context}</p>
                      </td>
                      <td className="px-4 py-4 text-slate-300">{item.owner}</td>
                      <td className="px-4 py-4 font-black text-gold">{item.amountLabel}</td>
                      <td className="px-4 py-4 text-slate-300">{item.method}</td>
                      <td className="px-4 py-4 font-mono text-xs text-slate-500">{item.reference || "—"}</td>
                      <td className="px-4 py-4">
                        <div className="flex justify-end gap-2">
                          <Button disabled={busyKey === `${key}:verify`} size="sm" onClick={() => onAction(item, "verify")}>
                            {busyKey === `${key}:verify` ? <Loader2 className="h-4 w-4 animate-spin" /> : <CheckCircle2 className="h-4 w-4" />}
                            Verifye
                          </Button>
                          <Button disabled={busyKey === `${key}:reject`} size="sm" variant="ghost" onClick={() => onAction(item, "reject")}>
                            {busyKey === `${key}:reject` ? <Loader2 className="h-4 w-4 animate-spin" /> : <XCircle className="h-4 w-4" />}
                            Refize
                          </Button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        ) : (
          <div className="grid place-items-center px-4 py-10 text-center">
            <CheckCircle2 className="h-10 w-10 text-emerald-300" />
            <p className="mt-3 font-black text-white">Queue pwòp</p>
            <p className="mt-1 text-sm text-slate-500">Pa gen peman k ap tann pou kounye a.</p>
          </div>
        )}
      </div>
    </Card>
  );
}

function MatchOps({
  matches,
  onAction,
  busyKey,
}: {
  matches: CeoMatch[];
  onAction: (match: CeoMatch, action: "cancel" | "complete" | "reopen") => void;
  busyKey: string;
}) {
  return (
    <Card className="p-5 sm:p-6" id="matches">
      <SectionHeader
        action={<Badge variant="muted">{matches.length} resan</Badge>}
        eyebrow="Operations"
        icon={RadioTower}
        title="Match control"
      />
      <div className="mt-5 overflow-hidden rounded-2xl border border-white/10">
        <div className="overflow-x-auto">
          <table className="w-full min-w-[900px] text-left text-sm">
            <thead className="bg-white/[0.04] text-xs uppercase tracking-[0.16em] text-slate-500">
              <tr>
                <th className="px-4 py-3">Match</th>
                <th className="px-4 py-3">Òganizatè</th>
                <th className="px-4 py-3">Patisipan</th>
                <th className="px-4 py-3">Dat</th>
                <th className="px-4 py-3">Risk</th>
                <th className="px-4 py-3 text-right">Aksyon</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/10">
              {matches.map((match) => {
                const canReopen = ["cancelled", "expired", "completed", "draft"].includes(match.status);
                const participantProgress = percent(match.approvedCount, match.maxParticipants);
                return (
                  <tr className="bg-white/[0.018] align-top transition hover:bg-violet-500/8" key={match.id}>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={matchStatusVariant(match.status)}>{match.statusLabel}</Badge>
                        {match.entryFee > 0 ? <Badge variant="gold">{match.entryFeeLabel}</Badge> : <Badge variant="muted">Gratis</Badge>}
                      </div>
                      <p className="mt-2 max-w-[280px] truncate font-black text-white">{match.title}</p>
                    </td>
                    <td className="px-4 py-4">
                      <p className="font-bold text-slate-200">{match.organizer.username}</p>
                      <p className="mt-1 text-xs text-slate-500">{match.organizer.phone || match.organizer.email || "—"}</p>
                    </td>
                    <td className="px-4 py-4">
                      <p className="font-black text-white">
                        {match.approvedCount}/{match.maxParticipants}
                      </p>
                      <div className="mt-2 h-1.5 w-28 overflow-hidden rounded-full bg-white/10">
                        <div className="h-full rounded-full bg-violet-400" style={{ width: `${participantProgress}%` }} />
                      </div>
                    </td>
                    <td className="px-4 py-4 text-slate-300">{formatShortDate(match.scheduledAt, true)}</td>
                    <td className="px-4 py-4">
                      <div className="flex flex-wrap gap-2">
                        <Badge variant={match.fraudFlags ? "live" : "success"}>{match.fraudFlags} flags</Badge>
                        <Badge variant="muted">{match.securityEvents} events</Badge>
                      </div>
                    </td>
                    <td className="px-4 py-4">
                      <div className="flex justify-end gap-2">
                        <Button asChild size="sm" variant="ghost">
                          <Link href={`/matches/${match.slug}`}>Piblik</Link>
                        </Button>
                        <Button disabled={busyKey === `${match.slug}:complete`} size="sm" onClick={() => onAction(match, "complete")}>
                          {busyKey === `${match.slug}:complete` ? <Loader2 className="h-4 w-4 animate-spin" /> : null}
                          Fini
                        </Button>
                        {canReopen ? (
                          <Button disabled={busyKey === `${match.slug}:reopen`} size="sm" variant="ghost" onClick={() => onAction(match, "reopen")}>
                            Reouvri
                          </Button>
                        ) : (
                          <Button disabled={busyKey === `${match.slug}:cancel`} size="sm" variant="ghost" onClick={() => onAction(match, "cancel")}>
                            Anile
                          </Button>
                        )}
                      </div>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </Card>
  );
}

function SecurityPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <Card className="p-5 sm:p-6" id="security">
      <SectionHeader
        action={<Badge variant={data.fraudFlags.length ? "live" : "success"}>{data.fraudFlags.length} ouvè</Badge>}
        eyebrow="Fairness"
        icon={ShieldAlert}
        title="Fraud & integrity"
      />
      <div className="mt-5 grid gap-3">
        <MetricLine
          helper="Verifye refresh/replay, sortie paj, ak security events"
          label="Flags ouvè"
          progress={percent(data.fraudFlags.length, Math.max(data.matches.length, 1))}
          tone={data.fraudFlags.length ? "red" : "green"}
          value={`${data.fraudFlags.length}`}
        />
        <MetricLine
          helper={`${data.operations.pendingParticipants} patisipan poko valide`}
          label="Patisipan pending"
          progress={percent(data.operations.pendingParticipants, Math.max(data.operations.totalParticipants, 1))}
          tone="gold"
          value={`${data.operations.pendingParticipants}`}
        />
      </div>
      <div className="mt-5 space-y-3">
        {data.fraudFlags.length ? (
          data.fraudFlags.map((flag) => (
            <div className={cn(glassTileClass(), "p-4")} key={flag.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-black text-white">{flag.type}</p>
                  <p className="mt-1 text-sm text-slate-400">
                    {flag.playerName || "—"} · {flag.matchTitle || "San match"}
                  </p>
                </div>
                <Badge variant={flag.severity === "high" ? "live" : "gold"}>{flag.riskScore}</Badge>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-2xl border border-emerald-400/16 bg-emerald-500/10 p-4 text-sm text-emerald-100">
            Pa gen flag ouvè. Siveyans match yo pwòp pou kounye a.
          </div>
        )}
      </div>
    </Card>
  );
}

function GrowthPanel({
  data,
  onSponsorAction,
  busyKey,
}: {
  data: CeoDashboardPayload;
  onSponsorAction: (sponsor: CeoSponsor, action: "activate" | "pause") => void;
  busyKey: string;
}) {
  return (
    <Card className="p-5 sm:p-6" id="growth">
      <SectionHeader
        action={<Badge variant="gold">{data.growth.activeSponsors}/{data.growth.sponsors} aktif</Badge>}
        eyebrow="Growth"
        icon={Megaphone}
        title="Sponsors & ads"
      />
      <div className="mt-5 grid gap-3 sm:grid-cols-3">
        <MetricLine label="Ads aktif" value={`${data.growth.activeAds}`} />
        <MetricLine label="Impressions" tone="green" value={`${data.growth.adImpressions}`} />
        <MetricLine label="Clicks" tone="gold" value={`${data.growth.adClicks}`} />
      </div>
      <div className="mt-5 grid gap-3 lg:grid-cols-2">
        {data.sponsors.map((sponsor) => (
          <div className={cn(glassTileClass(), "p-4")} key={sponsor.id}>
            <div className="flex items-start justify-between gap-3">
              <div>
                <p className="font-black text-white">{sponsor.name}</p>
                <p className="mt-1 text-sm text-slate-400">{sponsor.tierLabel}</p>
              </div>
              <Badge variant={sponsor.isActive ? "success" : "muted"}>
                {sponsor.isActive ? "Aktif" : "Poz"}
              </Badge>
            </div>
            <div className="mt-4 flex items-center justify-between gap-3">
              <span className="text-xs text-slate-500">Placement sponsor sou platform nan</span>
              <Button
                disabled={busyKey === `sponsor-${sponsor.id}`}
                size="sm"
                variant="ghost"
                onClick={() => onSponsorAction(sponsor, sponsor.isActive ? "pause" : "activate")}
              >
                {busyKey === `sponsor-${sponsor.id}` ? <Loader2 className="h-4 w-4 animate-spin" /> : <PauseCircle className="h-4 w-4" />}
                {sponsor.isActive ? "Poz" : "Aktive"}
              </Button>
            </div>
          </div>
        ))}
      </div>
    </Card>
  );
}

function WalletsAndSupportPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <section className="grid gap-6 xl:grid-cols-[1.05fr_0.95fr]" id="support">
      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant={data.moneyOps.frozenWallets ? "live" : "success"}>{data.moneyOps.frozenWallets} frozen</Badge>}
          eyebrow="Wallets"
          icon={Wallet}
          title="Wallets & retraits"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <FieldCard icon={Wallet} label="Wallets" value={data.moneyOps.wallets} />
          <FieldCard icon={Banknote} label="Balance total" tone="green" value={data.moneyOps.walletBalanceTotalLabel} />
          <FieldCard icon={Landmark} label="Retraits" tone="gold" value={data.finance.pendingWithdrawals} />
        </div>
        <div className="mt-5 overflow-hidden rounded-2xl border border-white/10">
          <div className="overflow-x-auto">
            <table className="w-full min-w-[680px] text-left text-sm">
              <thead className="bg-white/[0.04] text-xs uppercase tracking-[0.16em] text-slate-500">
                <tr>
                  <th className="px-4 py-3">Owner</th>
                  <th className="px-4 py-3">Type</th>
                  <th className="px-4 py-3">Balance</th>
                  <th className="px-4 py-3">Status</th>
                  <th className="px-4 py-3">Update</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-white/10">
                {data.wallets.map((wallet) => (
                  <tr className="bg-white/[0.018]" key={wallet.id}>
                    <td className="px-4 py-4 font-black text-white">{wallet.owner}</td>
                    <td className="px-4 py-4 text-slate-300">{wallet.ownerType}</td>
                    <td className="px-4 py-4 font-black text-gold">{wallet.balanceLabel}</td>
                    <td className="px-4 py-4">
                      <Badge variant={compactStatusVariant(wallet.status)}>{wallet.statusLabel}</Badge>
                    </td>
                    <td className="px-4 py-4 text-slate-400">{formatShortDate(wallet.updatedAt, true)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant={data.support.openDisputes ? "live" : "success"}>{data.support.openDisputes} disputes</Badge>}
          eyebrow="Support"
          icon={FileWarning}
          title="Disputes, refunds, notifications"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <FieldCard icon={FileWarning} label="Open disputes" tone={data.support.openDisputes ? "red" : "green"} value={data.support.openDisputes} />
          <FieldCard icon={BellRing} label="Notifications pending" tone="gold" value={data.support.pendingNotifications} />
          <FieldCard icon={XCircle} label="Notif failed" tone={data.support.failedNotifications ? "red" : "green"} value={data.support.failedNotifications} />
          <FieldCard icon={RefreshCw} label="Refunds pending" tone="red" value={data.finance.pendingRefunds} />
        </div>
        <div className="mt-5 space-y-3">
          {data.disputes.length ? (
            data.disputes.slice(0, 5).map((item: CeoDispute) => (
              <div className={cn(glassTileClass(), "p-4")} key={item.id}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate font-black text-white">{item.title}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {item.user} · {item.target}
                    </p>
                  </div>
                  <Badge variant={compactStatusVariant(item.status)}>{item.statusLabel}</Badge>
                </div>
              </div>
            ))
          ) : (
            <div className="rounded-2xl border border-emerald-400/16 bg-emerald-500/10 p-4 text-sm text-emerald-100">
              Pa gen dispute ouvè.
            </div>
          )}
        </div>
      </Card>
    </section>
  );
}

function TournamentRoomPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <section className="grid gap-6 xl:grid-cols-2">
      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="muted">{data.operations.tournaments} total</Badge>}
          eyebrow="Tounwa"
          icon={Trophy}
          title="Tounwa & salons payants"
        />
        <div className="mt-5 space-y-3">
          {data.tournaments.slice(0, 6).map((item) => (
            <div className={cn(glassTileClass(), "p-4")} key={item.id}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap gap-2">
                    <Badge variant={matchStatusVariant(item.status)}>{item.statusLabel}</Badge>
                    <Badge variant="gold">{item.entryFeeLabel}</Badge>
                  </div>
                  <p className="mt-2 truncate font-black text-white">{item.title}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {item.participants}/{item.maxParticipants} · {item.sponsors} sponsors · {formatShortDate(item.dateEvent, true)}
                  </p>
                </div>
                <p className="font-black text-gold">{item.totalPrizesLabel}</p>
              </div>
            </div>
          ))}
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="muted">{data.rooms.length} resan</Badge>}
          eyebrow="Rooms"
          icon={ClipboardList}
          title="Rooms prive / challenges"
        />
        <div className="mt-5 space-y-3">
          {data.rooms.slice(0, 6).map((item) => (
            <div className={cn(glassTileClass(), "p-4")} key={item.id}>
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex flex-wrap gap-2">
                    <Badge variant={item.isActive && !item.isExpired ? "success" : "muted"}>
                      {item.isActive && !item.isExpired ? "Aktif" : "Fèmen"}
                    </Badge>
                    <Badge variant="gold">{item.planLabel}</Badge>
                  </div>
                  <p className="mt-2 truncate font-black text-white">{item.name}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {item.creator} · {item.scores}/{item.maxMembers} scores
                  </p>
                </div>
                <div className="text-right text-sm">
                  <p className="font-black text-gold">{item.priceLabel}</p>
                  <p className="text-xs text-slate-500">{item.participantFeeLabel} entrée</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </Card>
    </section>
  );
}

function ContentSecurityLogsPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <section className="grid gap-6 xl:grid-cols-[0.95fr_1.05fr]" id="content">
      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="gold">{data.content.questions} questions</Badge>}
          eyebrow="Content"
          icon={Bot}
          title="Questions, IA, pratique"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          <FieldCard icon={DatabaseZap} label="Categories" value={data.content.categories} />
          <FieldCard icon={Sparkles} label="AI generations" tone="gold" value={data.content.aiGenerations} />
          <FieldCard icon={Users} label="Practice sessions" value={data.content.practiceSessions} />
          <FieldCard icon={Medal} label="Official scores" tone="green" value={data.content.officialScores} />
        </div>
        <div className="mt-5 space-y-3">
          {data.aiGenerations.length ? (
            data.aiGenerations.slice(0, 5).map((item) => (
              <div className={cn(glassTileClass(), "p-4")} key={item.id}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate font-black text-white">{item.topic}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {item.organizer || item.user} · {item.matchTitle || "San match"}
                    </p>
                  </div>
                  <Badge variant="muted">{item.tokensUsed} tokens</Badge>
                </div>
              </div>
            ))
          ) : (
            <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-4 text-sm text-slate-400">
              Pa gen generation AI ankò.
            </div>
          )}
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant={data.integrity.blockedRateLimits ? "live" : "success"}>{data.integrity.blockedRateLimits} blocks</Badge>}
          eyebrow="Security logs"
          icon={Flag}
          title="Sessions, devices, rate-limit"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-3">
          <FieldCard icon={Smartphone} label="Devices" value={data.integrity.deviceFingerprints} />
          <FieldCard icon={ShieldCheck} label="Active sessions" tone="green" value={data.integrity.activeSessions} />
          <FieldCard icon={ShieldAlert} label="Flagged sessions" tone={data.integrity.flaggedSessions ? "red" : "green"} value={data.integrity.flaggedSessions} />
          <FieldCard icon={Flag} label="Security events" tone="gold" value={data.integrity.securityEvents} />
          <FieldCard icon={Activity} label="Answer logs" value={data.integrity.answerLogs} />
          <FieldCard icon={AlertTriangle} label="Rate limit logs" tone={data.integrity.blockedRateLimits ? "red" : "green"} value={data.integrity.rateLimitLogs} />
        </div>
        <div className="mt-5 space-y-3">
          {data.securityEvents.length ? (
            data.securityEvents.slice(0, 6).map((item) => (
              <div className={cn(glassTileClass(), "p-4")} key={item.id}>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <p className="truncate font-black text-white">{item.eventType}</p>
                    <p className="mt-1 truncate text-xs text-slate-500">
                      {item.playerName || "—"} · {item.matchTitle || "San match"} · {item.ipAddress || "IP —"}
                    </p>
                  </div>
                  <span className="text-right text-xs text-slate-500">{formatShortDate(item.createdAt, true)}</span>
                </div>
              </div>
            ))
          ) : (
            <div className="rounded-2xl border border-emerald-400/16 bg-emerald-500/10 p-4 text-sm text-emerald-100">
              Pa gen security event resan.
            </div>
          )}
        </div>
      </Card>
    </section>
  );
}

function OrganizerRow({ organizer, rank }: { organizer: CeoOrganizer; rank: number }) {
  return (
    <div className={cn(glassTileClass(), "flex items-center justify-between gap-3 p-3")}>
      <div className="flex min-w-0 items-center gap-3">
        <div className="grid h-9 w-9 shrink-0 place-items-center rounded-xl bg-violet-500/15 text-sm font-black text-violet-100">
          {rank}
        </div>
        <div className="min-w-0">
          <p className="truncate font-black text-white">{organizer.username}</p>
          <p className="truncate text-xs text-slate-500">{organizer.activePlan || "San plan aktif"}</p>
        </div>
      </div>
      <div className="text-right">
        <p className="font-black text-gold">{organizer.matchesCount}</p>
        <p className="text-xs text-slate-500">match</p>
      </div>
    </div>
  );
}

function IntelligencePanel({ data }: { data: CeoDashboardPayload }) {
  const lowCategories = data.categories.filter((category) => !category.readyForPractice).slice(0, 4);
  const plans = data.plans.filter((plan) => plan.isActive);

  return (
    <div className="grid gap-6 lg:grid-cols-[0.9fr_1.1fr]">
      <Card className="p-5 sm:p-6">
        <SectionHeader eyebrow="Òganizatè" icon={BriefcaseBusiness} title="Top créateurs" />
        <div className="mt-5 space-y-3">
          {data.topOrganizers.slice(0, 8).map((organizer, index) => (
            <OrganizerRow key={organizer.id} organizer={organizer} rank={index + 1} />
          ))}
        </div>
      </Card>

      <Card className="p-5 sm:p-6">
        <SectionHeader
          action={<Badge variant="muted">{data.categories.length} kategori</Badge>}
          eyebrow="Knowledge base"
          icon={DatabaseZap}
          title="Sante kesyon yo"
        />
        <div className="mt-5 grid gap-3 sm:grid-cols-2">
          {data.categories.slice(0, 8).map((category) => (
            <div className={cn(glassTileClass(), "p-3")} key={category.id}>
              <div className="flex items-center justify-between gap-3">
                <p className="truncate font-bold text-white">
                  {category.icon} {category.name}
                </p>
                <Badge variant={category.readyForPractice ? "success" : "gold"}>{category.questionCount}</Badge>
              </div>
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-white/10">
                <div
                  className={cn("h-full rounded-full", category.readyForPractice ? "bg-emerald-400" : "bg-gold")}
                  style={{ width: `${percent(category.questionCount, 10)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
        <div className="mt-5 grid gap-3 lg:grid-cols-2">
          <div className={cn(glassTileClass(), "p-4")}>
            <p className="text-sm font-black text-white">Kategori ki bezwen kesyon</p>
            <p className="mt-1 text-xs text-slate-500">
              {lowCategories.length ? lowCategories.map((category) => category.name).join(", ") : "Tout kategori prensipal yo pare."}
            </p>
          </div>
          <div className={cn(glassTileClass(), "p-4")}>
            <p className="text-sm font-black text-white">Plan aktif</p>
            <p className="mt-1 text-xs text-slate-500">
              {plans.length ? plans.map((plan) => `${plan.name} ${plan.priceLabel}`).join(" · ") : "Pa gen plan aktif."}
            </p>
          </div>
        </div>
      </Card>
    </div>
  );
}

function AuditPanel({ data }: { data: CeoDashboardPayload }) {
  return (
    <Card className="p-5 sm:p-6" id="audit">
      <SectionHeader
        action={<Badge variant="muted">{data.audit.length} actions</Badge>}
        eyebrow="Audit"
        icon={ListChecks}
        title="Dènye aksyon CEO"
      />
      <div className="mt-5 grid gap-3 lg:grid-cols-2">
        {data.audit.length ? (
          data.audit.slice(0, 10).map((log) => (
            <div className={cn(glassTileClass(), "p-4")} key={log.id}>
              <div className="flex items-start justify-between gap-3">
                <div>
                  <p className="font-black text-white">{log.action}</p>
                  <p className="mt-1 text-xs text-slate-500">
                    {log.actor} · {log.targetType || "system"} #{log.targetId || "—"}
                  </p>
                </div>
                <p className="text-right text-xs text-slate-500">{formatShortDate(log.createdAt, true)}</p>
              </div>
            </div>
          ))
        ) : (
          <div className="rounded-2xl border border-white/10 bg-white/[0.035] p-5 text-sm text-slate-400">
            Audit la poko gen aksyon CEO. Lè ou valide peman, modifye sponsor, oswa chanje match, sa ap parèt la.
          </div>
        )}
      </div>
    </Card>
  );
}

function EmptyAccess({ error, onLogin, onHome }: { error: string; onLogin: () => void; onHome: () => void }) {
  return (
    <main className="arena-shell grid min-h-screen place-items-center px-4 text-white">
      <Card className="max-w-md p-6 text-center">
        <LockKeyhole className="mx-auto h-12 w-12 text-gold" />
        <h1 className="mt-4 text-2xl font-black text-white">Aksè internal</h1>
        <p className="mt-3 text-sm leading-6 text-slate-400">
          {error || "Ou bezwen yon kont admin platfòm pou ouvri console sa a."}
        </p>
        <div className="mt-6 flex justify-center gap-3">
          <Button onClick={onLogin}>Konekte</Button>
          <Button variant="ghost" onClick={onHome}>
            Akèy
          </Button>
        </div>
      </Card>
    </main>
  );
}

export default function CeoPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [data, setData] = useState<CeoDashboardPayload | null>(null);
  const [loading, setLoading] = useState(true);
  const [refreshing, setRefreshing] = useState(false);
  const [error, setError] = useState("");
  const [busyKey, setBusyKey] = useState("");

  async function load({ silent = false }: { silent?: boolean } = {}) {
    if (silent) setRefreshing(true);
    setError("");
    try {
      const currentUser = await getMe();
      if (!currentUser) {
        router.replace("/login?next=/ceo");
        return;
      }
      setUser(currentUser);
      const payload = await getCeoDashboard();
      setData(payload);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Console internal la pa disponib.");
    } finally {
      setLoading(false);
      setRefreshing(false);
    }
  }

  useEffect(() => {
    void load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const alertCount = useMemo(() => {
    if (!data) return 0;
    return data.pendingPayments.length + data.fraudFlags.length + data.operations.openDisputes;
  }, [data]);

  async function onLogout() {
    await logoutUser();
    router.replace("/");
  }

  async function paymentAction(item: CeoPaymentItem, action: "verify" | "reject") {
    const key = `${item.source}-${item.id}:${action}`;
    setBusyKey(key);
    try {
      await updateCeoPayment(item, action);
      await load({ silent: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Aksyon peman an pa pase.");
    } finally {
      setBusyKey("");
    }
  }

  async function matchAction(match: CeoMatch, action: "cancel" | "complete" | "reopen") {
    setBusyKey(`${match.slug}:${action}`);
    try {
      await updateCeoMatch(match.slug, action);
      await load({ silent: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Aksyon match la pa pase.");
    } finally {
      setBusyKey("");
    }
  }

  async function sponsorAction(sponsor: CeoSponsor, action: "activate" | "pause") {
    setBusyKey(`sponsor-${sponsor.id}`);
    try {
      await updateCeoSponsor(sponsor.id, action);
      await load({ silent: true });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Aksyon sponsor a pa pase.");
    } finally {
      setBusyKey("");
    }
  }

  if (loading) {
    return (
      <main className="arena-shell grid min-h-screen place-items-center text-white">
        <div className="text-center">
          <Loader2 className="mx-auto h-10 w-10 animate-spin text-violet-300" />
          <p className="mt-4 text-sm font-bold text-slate-400">Chaje command center...</p>
        </div>
      </main>
    );
  }

  if (!data) {
    return (
      <EmptyAccess
        error={error}
        onHome={() => router.replace("/")}
        onLogin={() => router.replace("/login?next=/ceo")}
      />
    );
  }

  return (
    <main className="arena-shell min-h-screen text-white">
      <div className="flex min-h-screen">
        <Sidebar user={user ?? data.user} />
        <div className="min-w-0 flex-1 px-4 pb-8 sm:px-6 xl:px-8">
          <TopBar
            data={data}
            onLogout={onLogout}
            onRefresh={() => void load({ silent: true })}
            refreshing={refreshing}
          />

          <div className="mx-auto max-w-[1440px] space-y-6 pt-6">
            {error ? (
              <div className="flex items-start gap-3 rounded-2xl border border-red-400/20 bg-red-500/10 p-4 text-sm font-bold text-red-100">
                <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0" />
                {error}
              </div>
            ) : null}

            <div className="flex flex-wrap items-center justify-between gap-3 xl:hidden">
              <Badge variant="gold">CEO Console</Badge>
              <Badge variant={alertCount ? "live" : "success"}>{alertCount} alert</Badge>
            </div>

            <HeroControl data={data} />
            <TodayAndSystemPanel data={data} />
            <StatsGrid stats={data.stats} />
            <MoneyOpsPanel data={data} />

            <section className="grid gap-6 2xl:grid-cols-[0.95fr_1.05fr]">
              <FinancePanel data={data} />
              <PaymentQueue busyKey={busyKey} items={data.pendingPayments} onAction={paymentAction} />
            </section>

            <TransactionsPanel data={data} />
            <MatchOps busyKey={busyKey} matches={data.matches} onAction={matchAction} />
            <WalletsAndSupportPanel data={data} />
            <TournamentRoomPanel data={data} />

            <section className="grid gap-6 xl:grid-cols-[0.8fr_1.2fr]">
              <SecurityPanel data={data} />
              <GrowthPanel busyKey={busyKey} data={data} onSponsorAction={sponsorAction} />
            </section>

            <ContentSecurityLogsPanel data={data} />
            <IntelligencePanel data={data} />
            <AuditPanel data={data} />

            <footer className="flex flex-wrap items-center justify-between gap-3 py-6 text-xs text-slate-500">
              <span>Internal only · {user?.username ?? data.user.username}</span>
              <span>{formatShortDate(data.generatedAt, true)}</span>
            </footer>
          </div>
        </div>
      </div>

      <div className="pointer-events-none fixed bottom-5 right-5 hidden rounded-2xl border border-gold/20 bg-gold/10 px-4 py-3 text-sm font-black text-gold shadow-gold backdrop-blur-xl xl:flex">
        <BellRing className="mr-2 h-4 w-4" />
        {alertCount} alert
      </div>
    </main>
  );
}
