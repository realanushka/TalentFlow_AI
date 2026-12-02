// Sidebar items. `permission` hides an item from roles that can't use it.
export const NAV_ITEMS: { href: string; label: string; ready: boolean; permission?: string }[] = [
  { href: "/dashboard", label: "Dashboard", ready: true },
  { href: "/jobs", label: "Jobs", ready: true },
  { href: "/candidates", label: "Candidates", ready: true },
  { href: "/pipeline", label: "Pipeline", ready: true },
  { href: "/interviews", label: "Interviews", ready: true },
  { href: "/analytics", label: "Analytics", ready: true },
  { href: "/settings/team", label: "Team", ready: true },
  { href: "/settings/organization", label: "Organization", ready: true },
  { href: "/settings/audit", label: "Audit log", ready: true, permission: "audit:read" },
];
