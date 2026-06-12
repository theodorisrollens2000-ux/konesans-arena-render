import { HomeContent } from "@/components/home-content";
import { getHomeData } from "@/lib/api";
import { fallbackHome } from "@/lib/fallback-home";

export const dynamic = "force-dynamic";

export default async function HomePage() {
  const data = await getHomeData().catch(() => fallbackHome);

  return <HomeContent data={data} />;
}
