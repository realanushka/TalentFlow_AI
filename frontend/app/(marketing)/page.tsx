import Link from "next/link";

import { buttonVariants } from "@/components/ui/button";

// Placeholder landing page. The full marketing page is built in Step 49.
export default function LandingPage() {
  return (
    <main className="flex flex-1 flex-col items-center justify-center gap-6 px-6 text-center">
      <h1 className="text-4xl font-semibold tracking-tight">TalentFlow AI</h1>
      <p className="text-lg text-muted-foreground">Recruit Smarter. Hire Better.</p>
      <p className="max-w-md text-sm text-muted-foreground">
        AI assists recruiters. It never makes hiring decisions or automatically rejects candidates.
      </p>
      {/* A link styled as a button: keeps link semantics for navigation. */}
      <Link href="/login" className={buttonVariants()}>
        Sign in
      </Link>
    </main>
  );
}
