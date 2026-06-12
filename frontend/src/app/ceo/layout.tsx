import type { Metadata } from "next";
import type React from "react";

export const metadata: Metadata = {
  title: "Konesans CEO",
  robots: {
    index: false,
    follow: false,
  },
};

export default function CeoLayout({ children }: { children: React.ReactNode }) {
  return children;
}
