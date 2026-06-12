import {
  Banknote,
  CalendarClock,
  Crown,
  Gamepad2,
  Gem,
  Headphones,
  ListChecks,
  Rocket,
  ShieldCheck,
  Trophy,
  Users,
  WalletCards,
} from "lucide-react";

const icons = {
  Banknote,
  CalendarClock,
  Crown,
  Gamepad2,
  Gem,
  Headphones,
  ListChecks,
  Rocket,
  ShieldCheck,
  Trophy,
  Users,
  WalletCards,
};

export type IconName = keyof typeof icons;

export function IconByName({
  name,
  className,
}: {
  name: string;
  className?: string;
}) {
  const Icon = icons[name as IconName] ?? Trophy;
  return <Icon className={className} />;
}
