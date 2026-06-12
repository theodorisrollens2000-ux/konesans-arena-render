import { Suspense } from "react";

import { AuthShell } from "@/components/auth-shell";
import { Skeleton } from "@/components/ui/skeleton";
import { LoginForm } from "./login-form";

export default function LoginPage() {
  return (
    <AuthShell
      subtitle="Aksè òganizatè pou kontwole match, patisipan, ak rezilta yo."
      title="Konekte"
    >
      <Suspense fallback={<Skeleton className="h-64 w-full" />}>
        <LoginForm />
      </Suspense>
    </AuthShell>
  );
}
