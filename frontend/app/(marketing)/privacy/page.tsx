import type { Metadata } from "next";

import { Contact, LegalPage } from "@/components/common/legal-page";
import { OPERATOR } from "@/lib/legal";

export const metadata: Metadata = { title: "Privacy notice · TalentFlow AI" };

export default function PrivacyPage() {
  return (
    <LegalPage title="Privacy notice">
      <p>
        This notice explains what TalentFlow AI stores, why, who processes it and how to get it deleted. TalentFlow AI is
        a beta service run by {OPERATOR}. Questions: <Contact />.
      </p>

      <h2>Two kinds of people, two roles</h2>
      <ul>
        <li>
          <strong>Users</strong> (recruiters and their teammates): we hold your account data and are responsible for it.
        </li>
        <li>
          <strong>Candidates</strong> whose resumes users upload: the recruiting organization decides what to upload and
          why, and is responsible for having a lawful basis to do so. We process that data on its behalf. Candidates who
          want to see, correct or delete their data should contact the organization they applied to; we help it do so.
        </li>
      </ul>

      <h2>What we store</h2>
      <ul>
        <li>Account: email address, password (handled by our authentication provider; we never see it), organizations and roles.</li>
        <li>Recruiting data that users add: jobs, resumes (PDF files and their text), AI-extracted profiles, corrections, applications, pipeline stages, notes, interview questions and match results.</li>
        <li>An audit log of sensitive actions (for example role changes, deletions, resume access). It records who did what and when, with ids and field names but no personal details.</li>
        <li>Usage events for the beta, such as &ldquo;a match explanation was viewed&rdquo; or &ldquo;an AI call took 2 seconds and used 800 tokens&rdquo;. They hold ids, counts and timings, never resume text or contact details.</li>
        <li>Feedback you send with the in-app Feedback button, and the page you were on.</li>
      </ul>
      <p>
        We do <strong>not</strong> extract or use age, gender, ethnicity, religion, nationality, marital status, disability
        or similar characteristics from resumes, and the AI is instructed and checked not to.
      </p>

      <h2>Why</h2>
      <ul>
        <li>To provide the service you signed up for: storing, reading and matching resumes, and running your pipeline.</li>
        <li>To keep it secure: authentication, organization isolation, audit logging, abuse limits.</li>
        <li>To improve the beta: usage events and feedback tell us what works and what doesn&apos;t.</li>
      </ul>
      <p>We don&apos;t sell data, show ads, or use tracking or advertising cookies.</p>

      <h2>Who processes data for us</h2>
      <ul>
        <li><strong>Supabase</strong>: database, sign-in and private file storage.</li>
        <li><strong>Render</strong>: hosting of the website and API.</li>
        <li>
          <strong>Google (Gemini API)</strong>: AI reading of resume text, job descriptions and interview preparation.
          During the beta this may use Google&apos;s free tier, under which Google may use submitted content to improve its
          products. <strong>Please upload only test or synthetic resumes</strong> until we tell you this has changed.
        </li>
        <li><strong>Sentry</strong> (if enabled): error reports, with emails, phone numbers, request bodies and sign-in tokens removed before they are sent.</li>
      </ul>

      <h2>How it&apos;s protected</h2>
      <ul>
        <li>Encrypted connections (HTTPS) everywhere.</li>
        <li>Each organization&apos;s data is separated in the database itself (row-level security) and tested against cross-organization access on every change.</li>
        <li>Resume files are in private storage; viewing one uses a link that expires within 5 minutes.</li>
        <li>Logs are scrubbed of emails, phone numbers and resume text.</li>
      </ul>

      <h2>How long we keep it</h2>
      <ul>
        <li>Admins can permanently delete a candidate at any time: the resume file, the profile and everything linked to it.</li>
        <li>Organization owners can set a retention period, after which inactive candidates are deleted automatically.</li>
        <li>Audit log entries and usage events are kept for the life of the organization; they contain no candidate details.</li>
        <li>To close your account or remove an organization and all its data, <Contact />.</li>
      </ul>

      <h2>Your rights</h2>
      <p>
        Depending on where you live, you may have the right to access, correct, delete or export your data, and to
        object to or restrict its processing. To use them, <Contact />. If you&apos;re a candidate, please contact the
        organization you applied to first.
      </p>

      <h2>Changes</h2>
      <p>This is a beta. If this notice changes in a way that matters, we&apos;ll tell users by email or in the app before it takes effect.</p>
    </LegalPage>
  );
}
