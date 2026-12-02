// Sidebar items. `ready: false` items are shown as "soon" until their week is built.
export const NAV_ITEMS = [
  { href: "/dashboard", label: "Dashboard", ready: true },
  { href: "/jobs", label: "Jobs", ready: true },
  { href: "/candidates", label: "Candidates", ready: true },
  { href: "/pipeline", label: "Pipeline", ready: true },
  { href: "/interviews", label: "Interviews", ready: true },
  { href: "/analytics", label: "Analytics", ready: true },
  { href: "/settings/team", label: "Team", ready: true },
] as const;
