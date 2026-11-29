"use client";

import { Card, CardContent, CardDescription, CardHeader, CardTitle } from "@/components/ui/card";
import { useOrg } from "@/lib/org-context";

const COMING_UP = [
  { title: "Jobs", text: "Create roles with required and preferred skills.", week: "Week 2" },
  { title: "Resumes", text: "Upload PDFs and review extracted profiles.", week: "Weeks 2–3" },
  { title: "Matching", text: "Explainable candidate–job matches with evidence.", week: "Week 3" },
  { title: "Pipeline", text: "Move candidates from Applied to Hired.", week: "Week 2" },
];

export default function DashboardPage() {
  const { activeOrg } = useOrg();
  if (!activeOrg) return null;

  return (
    <div className="flex max-w-5xl flex-col gap-6">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight">{activeOrg.organization_name}</h1>
        <p className="text-sm text-muted-foreground">
          You&apos;re signed in as <span className="capitalize">{activeOrg.role}</span>.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Your workspace is ready</CardTitle>
          <CardDescription>
            Invite your team from the Team page. Recruiting features arrive over the next weeks.
          </CardDescription>
        </CardHeader>
      </Card>

      <div className="grid gap-4 sm:grid-cols-2">
        {COMING_UP.map((item) => (
          <Card key={item.title} className="opacity-80">
            <CardHeader>
              <CardTitle className="text-base">{item.title}</CardTitle>
              <CardDescription>{item.text}</CardDescription>
            </CardHeader>
            <CardContent>
              <span className="rounded-full bg-muted px-2 py-0.5 text-xs text-muted-foreground">
                {item.week}
              </span>
            </CardContent>
          </Card>
        ))}
      </div>
    </div>
  );
}
