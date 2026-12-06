export const STATUS: Record<string, string> = { drafted: "Drafted", test_sent: "Test sent", contacted: "Contacted (manual)", replied: "Replied (manual)", archived: "Archived" };
export const TONE: Record<string, "slate" | "green" | "amber" | "indigo"> = { drafted: "slate", test_sent: "indigo", contacted: "amber", replied: "green", archived: "slate" };
export const EMAIL_STATUS: Record<string, string> = {
  unknown: "Not available", published: "Published on an official page (deliverability not checked)",
  syntax_ok: "Syntax valid", mx_ok: "Domain accepts email (MX found)", verified: "Mailbox verified" };
export const fmt = (d?: string | null) => (d ? new Date(d).toLocaleString() : "unknown");
