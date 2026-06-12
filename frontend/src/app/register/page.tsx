import { Suspense } from "react";

import { AuthShell } from "@/components/auth-shell";
import { Skeleton } from "@/components/ui/skeleton";
import { RegisterForm } from "./register-form";

export default function RegisterPage() {
  return (
    <AuthShell
      subtitle="Lanse konkou w, valide patisipan yo, epi swiv classement lan."
      title="Kreye yon kont"
    >
      <Suspense fallback={<Skeleton className="h-96 w-full" />}>
        <RegisterForm />
      </Suspense>
    </AuthShell>
  );
}
