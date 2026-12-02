"use client";

import { useOrg } from "@/lib/org-context";
import type { Role } from "@/services/types";

// Mirrors backend core/permissions.py. Only used to hide/disable UI; the backend enforces it.
const PERMISSIONS: Record<Role, string[]> = {
  viewer: ["members:read", "jobs:read", "candidates:read", "analytics:read"],
  recruiter: [],
  admin: [],
  owner: [],
};
PERMISSIONS.recruiter = [...PERMISSIONS.viewer, "jobs:write", "candidates:write", "pipeline:write"];
PERMISSIONS.admin = [...PERMISSIONS.recruiter, "members:manage", "candidates:delete", "audit:read"];
PERMISSIONS.owner = [...PERMISSIONS.admin, "org:manage"];

export function usePermissions() {
  const { activeOrg } = useOrg();
  const role = activeOrg?.role;
  return { can: (permission: string) => !!role && PERMISSIONS[role].includes(permission) };
}
