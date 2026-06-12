"use client";

import { ArrowRight, Megaphone } from "lucide-react";
import { useEffect, useMemo, useState } from "react";

import { trackAdEvent } from "@/lib/api";
import type { SponsorSpotlightItem } from "@/lib/types";
import { cn } from "@/lib/utils";

const ROTATION_MS = 20_000;

function initials(label: string) {
  return label
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((part) => part[0])
    .join("")
    .toUpperCase();
}

export function SponsorSpotlight({ items }: { items: SponsorSpotlightItem[] }) {
  const cleanItems = useMemo(
    () => items.filter((item) => item.label.trim().length > 0),
    [items],
  );
  const [activeIndex, setActiveIndex] = useState(0);

  useEffect(() => {
    if (cleanItems.length <= 1) return;
    const timer = window.setInterval(() => {
      setActiveIndex((index) => (index + 1) % cleanItems.length);
    }, ROTATION_MS);
    return () => window.clearInterval(timer);
  }, [cleanItems.length]);

  const activeItem = cleanItems[activeIndex];

  useEffect(() => {
    if (!activeItem?.placementId) return;
    void trackAdEvent(activeItem.placementId, "impression");
  }, [activeItem?.placementId]);

  if (!activeItem) return null;

  const content = (
    <div className="group relative overflow-hidden rounded-3xl border border-white/10 bg-white/[0.045] p-4 shadow-glass transition hover:border-violet-400/45">
      <div className="absolute inset-0 bg-[radial-gradient(circle_at_20%_20%,rgba(139,92,246,0.22),transparent_34%),radial-gradient(circle_at_85%_20%,rgba(249,200,70,0.16),transparent_30%)]" />
      <div className="relative grid gap-4 md:grid-cols-[0.44fr_1fr] md:items-center">
        <div className="relative min-h-44 overflow-hidden rounded-2xl border border-white/10 bg-[#0b0d20]">
          {activeItem.imageUrl ? (
            <img
              alt=""
              className="h-full min-h-44 w-full object-cover transition duration-700 group-hover:scale-105"
              src={activeItem.imageUrl}
            />
          ) : (
            <div className="sponsor-animated-art grid min-h-44 place-items-center">
              <span className="grid h-20 w-20 place-items-center rounded-3xl border border-gold/30 bg-gold/15 text-3xl font-black text-gold shadow-gold">
                {initials(activeItem.label) || <Megaphone className="h-9 w-9" />}
              </span>
            </div>
          )}
          <div className="absolute inset-0 bg-gradient-to-t from-[#070817]/65 via-transparent to-transparent" />
        </div>

        <div className="relative p-1 md:p-3">
          <p className="text-xs font-black uppercase tracking-[0.18em] text-violet-300">
            Sponsor spotlight
          </p>
          <h3 className="mt-3 text-3xl font-black leading-tight text-white md:text-4xl">
            {activeItem.label}
          </h3>
          <p className="mt-3 max-w-xl text-sm leading-6 text-slate-300">
            {activeItem.meta}
          </p>

          <div className="mt-6 flex flex-wrap items-center gap-3">
            {cleanItems.map((item, index) => (
              <span
                className={cn(
                  "h-2.5 rounded-full transition-all",
                  index === activeIndex ? "w-10 bg-gold" : "w-2.5 bg-white/20",
                )}
                key={item.id}
              />
            ))}
          </div>
          <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-white/10">
            <div className="sponsor-spotlight-progress h-full rounded-full bg-gradient-to-r from-violet-400 to-gold" />
          </div>
        </div>

        {activeItem.href ? (
          <span className="absolute bottom-5 right-5 hidden h-11 w-11 place-items-center rounded-2xl border border-white/10 bg-white/10 text-gold transition group-hover:translate-x-1 md:grid">
            <ArrowRight className="h-5 w-5" />
          </span>
        ) : null}
      </div>
    </div>
  );

  if (!activeItem.href) return content;

  return (
    <a
      href={activeItem.href}
      rel="noopener noreferrer"
      target="_blank"
      onClick={() => {
        if (activeItem.placementId) {
          void trackAdEvent(activeItem.placementId, "click");
        }
      }}
    >
      {content}
    </a>
  );
}
