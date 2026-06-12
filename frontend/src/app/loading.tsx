import { Skeleton } from "@/components/ui/skeleton";

export default function Loading() {
  return (
    <main className="arena-shell min-h-screen p-5 text-white">
      <div className="container space-y-8 py-8">
        <div className="flex items-center justify-between">
          <Skeleton className="h-12 w-44" />
          <Skeleton className="h-12 w-32" />
        </div>
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="space-y-5">
            <Skeleton className="h-8 w-56" />
            <Skeleton className="h-40 w-full" />
            <Skeleton className="h-14 w-72" />
          </div>
          <Skeleton className="h-[420px] w-full" />
        </div>
        <div className="grid gap-4 md:grid-cols-4">
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
          <Skeleton className="h-28" />
        </div>
      </div>
    </main>
  );
}
