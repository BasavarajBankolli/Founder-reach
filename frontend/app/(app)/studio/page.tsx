"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { api, post } from "@/lib/api";
import { STATUS, TONE, fmt } from "@/lib/status";
import type { Draft, Match } from "@/lib/types";
import { Badge, Button, Card, Empty, Notice } from "@/components/ui";

export default function StudioHome() {
  const router = useRouter();
  const [drafts, setDrafts] = useState<Draft[]>([]); const [top, setTop] = useState<Match[]>([]);
  const [err, setErr] = useState(""); const [busy, setBusy] = useState<number | null>(null);
  useEffect(() => {
    api<{ items: Draft[] }>("/emails").then(r => setDrafts(r.items)).catch(e => setErr(e.message));
    api<{ items: Match[] }>("/matches").then(r => setTop(r.items.slice(0, 5))).catch(() => {});
  }, []);
  async function start(fid: number) {
    setBusy(fid); setErr("");
    try { const d = await post<{ id: number; notes: string[] }>("/emails/generate", { founder_id: fid });
      sessionStorage.setItem(`notes:${d.id}`, JSON.stringify(d.notes)); router.push(`/studio/${d.id}`); }
    catch (e) { setErr((e as Error).message); setBusy(null); }
  }
  return (
    <div className="space-y-5">
      <div><h1 className="text-xl font-semibold">Email Studio</h1><p className="text-sm text-navy-500">Draft, edit and test-send emails. Test sends go only to your own address.</p></div>
      {err && <Notice kind="error">{err}</Notice>}
      <div><h2 className="mb-2 font-medium">Start a new email</h2>
        {top.length === 0 ? <Empty title="Run matching first" hint="Emails are drafted for founders on your match list, or from any founder page." action={<Link href="/matches" className="text-sm font-medium text-brand-600">Go to Founder Matches</Link>} /> :
          <div className="space-y-2">{top.map(m => <Card key={m.founder_id} className="flex items-center justify-between py-3">
            <div><p className="font-medium">{m.founder_name} <span className="font-normal text-navy-500">· {m.startup_name}</span></p><p className="text-xs text-navy-500">Match {Math.round(m.score)}/100</p></div>
            <Button variant="ghost" loading={busy === m.founder_id} onClick={() => start(m.founder_id)}>Draft email</Button></Card>)}</div>}
      </div>
      {drafts.length > 0 && <div><h2 className="mb-2 font-medium">Your drafts</h2><div className="space-y-2">
        {drafts.map(d => <Link key={d.id} href={`/studio/${d.id}`}><Card className="flex items-center justify-between py-3 hover:border-brand-600">
          <div><p className="font-medium">{d.subject}</p><p className="text-xs text-navy-500">{d.founder_name} · {d.startup_name} · {fmt(d.last_activity)}</p></div>
          <Badge tone={TONE[d.status]}>{STATUS[d.status]}</Badge></Card></Link>)}</div></div>}
    </div>
  );
}
