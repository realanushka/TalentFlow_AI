import type { Metadata } from "next";
import Link from "next/link";

import { Contact, LegalPage } from "@/components/common/legal-page";
import { OPERATOR } from "@/lib/legal";

export const metadata: Metadata = { title: "Beta terms · TalentFlow AI" };

export default function TermsPage() {
  return (
    <LegalPage title="Beta terms">
      <p>
        Thank you for testing TalentFlow AI. These terms apply to the free beta run by {OPERATOR}. By creating an account
        you agree to them. Questions: <Contact />.
      </p>

      <h2>It&apos;s a beta</h2>
      <ul>
        <li>The service is free during the beta and provided &ldquo;as is&rdquo;, without guarantees of availability, accuracy or fitness for a particular purpose.</li>
        <li>Features may change, and the service may be paused, slow to wake up after a quiet period, or ended. We&apos;ll give notice before ending the beta.</li>
        <li>Keep your own copies of anything important.</li>
      </ul>

      <h2>AI assists; you decide</h2>
      <ul>
        <li>Extracted profiles, skill suggestions, match scores and interview questions can be wrong or incomplete. Check the evidence shown with each one.</li>
        <li>Match scores are an assistance signal. They are not a measure of anyone&apos;s ability, and you must not reject or advance a candidate on the score alone.</li>
        <li>You are responsible for your hiring decisions and for following employment and anti-discrimination law where you hire.</li>
      </ul>

      <h2>Your data and candidates&apos; data</h2>
      <ul>
        <li>
          <strong>During the beta, upload only test or synthetic resumes</strong> unless we&apos;ve told you that real
          candidate data is supported (see the <Link href="/privacy" className="underline underline-offset-4">privacy notice</Link> about the AI provider).
        </li>
        <li>Upload only data you have the right to process, and only for recruiting.</li>
        <li>Your organization&apos;s data belongs to your organization. You can delete candidates at any time, and ask us to delete your organization.</li>
      </ul>

      <h2>Acceptable use</h2>
      <ul>
        <li>No attempts to access other organizations&apos; data, bypass limits or security, or overload the service.</li>
        <li>No unlawful, discriminatory or harmful use, and no uploading of malware.</li>
        <li>We may suspend accounts that break these rules.</li>
      </ul>

      <h2>Feedback</h2>
      <p>Feedback is the point of the beta. You allow us to use your suggestions to improve TalentFlow AI, without any obligation to you.</p>

      <h2>Liability</h2>
      <p>
        To the extent the law allows, we aren&apos;t liable for indirect or consequential losses, or for decisions made
        using the service. Nothing in these terms limits liability that can&apos;t be limited by law.
      </p>

      <h2>Ending</h2>
      <p>You can stop using the beta at any time. To have your account and data removed, <Contact />.</p>
    </LegalPage>
  );
}
