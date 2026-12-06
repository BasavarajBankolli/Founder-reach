"use client";
import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ExternalLink, Mail } from "lucide-react";
import { api, post } from "@/lib/api";
import { EMAIL_STATUS, fmt } from "@/lib/status";
import type { FounderDetail, Match } from "@/lib/types";
import { Badge, Button, Card, Notice } from "@/components/ui";

const Row = ({ label, children }: { label: string; children: React.ReactNode }) =>
  <div className="grid grid-cols-3 gap-2 border-b border-slate-100 py-2 text-sm last:border-0"><dt className="text-navy-500">{label}</dt><dd className="col-span-2">{children}</dd></div>;
const Unknown = () => <span className="text-navy-500">Unknown</span>;

export default function FounderPage() {
  const { id } = useParams<{ id: string }>(); const router = useRouter();
  const [f, setF] = useState<FounderDetail | null>(null); const [m, setM] = useState<Match | null>(null);
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);
  useEffect(() => {
    api<FounderDetail>(`/founders/${id}`).then(setF).catch(e => setErr(e.message));
    api<{ items: Match[] }>("/matches").then(r => setM(r.items.find(x => String(x.founder_id) === id) ?? null)).catch(() => {});
  }, [id]);
  async function draft() {
    setBusy(true); setErr("");
    try {
      const d = await post<{ id: number; notes: string[] }>("/emails/generate", { founder_id: Number(id) });
      sessionStorage.setItem(`notes:${d.id}`, JSON.stringify(d.notes)); router.push(`/studio/${d.id}`);
    } catch (e) { setErr((e as Error).message); setBusy(false); }
  }
  if (!f) return err ? <Notice kind="error">{err}</Notice> : <p className="text-sm text-navy-500">Loading…</p>;
  const s = f.startup; const sources = [...f.sources, ...(s.sources ?? [])];
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><h1 className="text-xl font-semibold">{f.name}</h1><p className="text-sm text-navy-500">{f.designation} at {s.name}</p></div>
        <Button onClick={draft} loading={busy}><Mail className="h-4 w-4" />Write email</Button>
      </div>
      {err && <Notice kind="error">{err} {err.includes("profile") && <Link href="/profile" className="font-medium underline">Go to My Profile</Link>}</Notice>}
      <div className="grid gap-4 md:grid-cols-2">
        <Card><h2 className="mb-2 font-medium">Founder</h2><dl>
          <Row label="Background">{f.background === "unknown" ? <Unknown /> : f.background}</Row>
          <Row label="LinkedIn">{f.linkedin_url === "unknown" ? <Unknown /> : <a className="text-brand-600" href={f.linkedin_url} target="_blank" rel="noreferrer">Profile</a>}</Row>
          <Row label="Public email">{f.public_email === "unknown" ? <span className="text-navy-500">Not available. We only store emails published on official pages.</span> : f.public_email}</Row>
          <Row label="Email status"><Badge tone={f.email_status === "unknown" ? "amber" : "indigo"}>{EMAIL_STATUS[f.email_status]}</Badge></Row>
          <Row label="Last verified">{fmt(f.last_verified_at)}</Row></dl></Card>
        <Card><h2 className="mb-2 font-medium">{s.name}</h2><dl>
          <Row label="About">{s.description === "unknown" ? <Unknown /> : s.description}</Row>
          <Row label="Industry">{s.industry}</Row><Row label="Location">{s.location}</Row><Row label="Stage">{s.stage}</Row>
          <Row label="Funding">{s.funding_info === "unknown" ? <Unknown /> : s.funding_info}</Row>
          <Row label="Website">{s.website === "unknown" ? <Unknown /> : <a className="text-brand-600" href={s.website} target="_blank" rel="noreferrer">{s.website}</a>}</Row></dl></Card>
      </div>
      <Card><h2 className="mb-2 font-medium">Why this person matches you</h2>
        {!m ? <p className="text-sm text-navy-500">Run matching on the <Link href="/matches" className="text-brand-600">Founder Matches</Link> page to see this.</p> : <>
          <p className="text-sm"><b>{Math.round(m.score)}/100.</b> {m.explanation}</p>
          <ul className="mt-2 space-y-1 text-xs text-navy-500">{m.factors.map(x => <li key={x.name}>{x.name}: {x.evidence}</li>)}</ul></>}</Card>
      <Card><h2 className="mb-2 font-medium">Sources</h2>
        <ul className="space-y-1 text-sm">{sources.map((x, i) => <li key={i}><a href={x.url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-brand-600">{x.note || x.url} <ExternalLink className="h-3 w-3" /></a></li>)}</ul></Card>
    </div>
  );
}
