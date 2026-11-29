// Sidebar items. `ready: false` items are shown as "soon" until their week is built.
export const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", ready: true },
  { href: "/jobs", label: "Jobs", ready: false },
  { href: "/candidates", label: "Candidates", ready: false },
  { href: "/pipeline", label: "Pipeline", ready: false },
  { href: "/interviews", label: "Interviews", ready: false },
  { href: "/analytics", label: "Analytics", ready: false },
  { href: "/settings/team", label: "Team", ready: true },
] as const;
