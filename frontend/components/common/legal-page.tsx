import Link from "next/link";
import type { ReactNode } from "react";

import { CONTACT_EMAIL, LEGAL_UPDATED, OPERATOR } from "@/lib/legal";

export function LegalPage({ title, children }: { title: string; children: ReactNode }) {
  return (
    <div className="flex flex-1 flex-col">
      <header className="border-b">
        <div className="mx-auto flex h-14 max-w-3xl items-center px-6">
          <Link href="/" className="font-semibold tracking-tight">
            TalentFlow AI
          </Link>
        </div>
      </header>
      <main id="main" className="mx-auto w-full max-w-3xl px-6 py-12">
        <h1 className="text-3xl font-semibold tracking-tight">{title}</h1>
        <p className="mt-2 text-sm text-muted-foreground">Last updated {LEGAL_UPDATED} · Beta</p>
        <div className="mt-8 flex flex-col gap-6 text-sm leading-relaxed [&_h2]:mt-4 [&_h2]:text-lg [&_h2]:font-semibold [&_li]:ml-5 [&_li]:list-disc [&_ul]:flex [&_ul]:flex-col [&_ul]:gap-1.5">
          {children}
        </div>
      </main>
    </div>
  );
}

/** "Contact <operator> at <email>", or a neutral fallback when no email is configured. */
export function Contact() {
  return CONTACT_EMAIL ? (
    <>
      contact {OPERATOR} at{" "}
      <a href={`mailto:${CONTACT_EMAIL}`} className="underline underline-offset-4">
        {CONTACT_EMAIL}
      </a>
    </>
  ) : (
    <>contact {OPERATOR} using the address in your beta invitation, or the Feedback button in the app</>
  );
}
