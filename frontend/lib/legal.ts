// Who runs the beta and how to reach them, shown on /terms and /privacy.
// Set NEXT_PUBLIC_OPERATOR_NAME and NEXT_PUBLIC_CONTACT_EMAIL (frontend/.env.local and Render).
export const OPERATOR = process.env.NEXT_PUBLIC_OPERATOR_NAME?.trim() || "the TalentFlow AI team";
export const CONTACT_EMAIL = process.env.NEXT_PUBLIC_CONTACT_EMAIL?.trim() || "";
export const LEGAL_UPDATED = "3 December 2026";

/** Route template for feedback: ids are replaced so no record identifiers are sent. */
export function routeTemplate(pathname: string): string {
  return pathname
    .split("/")
    .map((part) => (/^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i.test(part) ? "[id]" : part))
    .join("/")
    .slice(0, 200);
}
