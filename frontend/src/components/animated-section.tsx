"use client";

import { motion } from "motion/react";
import type { PropsWithChildren } from "react";

import { cn } from "@/lib/utils";

type AnimatedSectionProps = PropsWithChildren<
  {
    id?: string;
    className?: string;
    delay?: number;
  }
>;

export function AnimatedSection({
  children,
  className,
  delay = 0,
  ...props
}: AnimatedSectionProps) {
  return (
    <motion.section
      className={cn(className)}
      initial={{ opacity: 0, y: 18 }}
      whileInView={{ opacity: 1, y: 0 }}
      viewport={{ once: true, margin: "-80px" }}
      transition={{ duration: 0.55, ease: "easeOut", delay }}
      {...props}
    >
      {children}
    </motion.section>
  );
}
