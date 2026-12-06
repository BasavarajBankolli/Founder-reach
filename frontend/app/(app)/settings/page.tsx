"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import type { Health } from "@/lib/types";
import { Badge, Card, Notice } from "@/components/ui";

const Row = ({ label, children }: { label: string; children: React.ReactNode }) =>
  <div className="flex items-center justify-between border-b border-slate-100 py-3 text-sm last:border-0"><span>{label}</span><span>{children}</span></div>;

export default function SettingsPage() {
  const [email, setEmail] = useState(""); const [h, setH] = useState<Health | null>(null); const [err, setErr] = useState("");
  useEffect(() => {
    api<{ email: string }>("/auth/me").then(r => setEmail(r.email)).catch(e => setErr(e.message));
    api<Health>("/health").then(setH).catch(e => setErr(e.message));
  }, []);
  const llm = !h ? "…" : h.llm_provider === "none" ? "Off (templates only)" : h.llm_provider === "ollama" ? (h.ollama_ready ? "Ollama (local model ready)" : "Ollama selected, but the model is not reachable. Templates are used.") : "Groq";
  return (
    <div className="space-y-5">
      <div><h1 className="text-xl font-semibold">Settings</h1><p className="text-sm text-navy-500">Read-only status of this installation.</p></div>
      {err && <Notice kind="error">{err}</Notice>}
      <Card>
        <Row label="Account email">{email}</Row>
        <Row label="Test email recipient"><span className="flex items-center gap-2">{email}<Badge tone="green">Locked to you</Badge></span></Row>
        <Row label="Email delivery">{!h ? "…" : h.smtp_configured ? <Badge tone="green">Gmail SMTP configured</Badge> : <Badge tone="amber">Local outbox (no SMTP)</Badge>}</Row>
        <Row label="AI model">{llm}</Row>
      </Card>
      <Notice kind="info">The test recipient is fixed to your account email on the server for this assignment. It can&apos;t be changed here, and no founder can ever be emailed. AI and email settings are changed in the <code>.env</code> file, never in the browser.</Notice>
    </div>
  );
}
