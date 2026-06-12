"use client";

import { useEffect, type ReactNode } from "react";

import { trackAdEvent } from "@/lib/api";

type TrackedAdLinkProps = {
  children: ReactNode;
  className?: string;
  href?: string;
  placementId?: number;
};

export function TrackedAdLink({
  children,
  className,
  href,
  placementId,
}: TrackedAdLinkProps) {
  useEffect(() => {
    if (!placementId) return;
    void trackAdEvent(placementId, "impression");
  }, [placementId]);

  if (!href) {
    return <span className={className}>{children}</span>;
  }

  return (
    <a
      className={className}
      href={href}
      rel="noopener noreferrer"
      target="_blank"
      onClick={() => {
        if (placementId) {
          void trackAdEvent(placementId, "click");
        }
      }}
    >
      {children}
    </a>
  );
}
