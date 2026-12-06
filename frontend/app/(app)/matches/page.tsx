"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { RefreshCw, Wand2 } from "lucide-react";
import { api, post } from "@/lib/api";
import type { Match } from "@/lib/types";
import { Badge, Button, Card, Empty, Notice } from "@/components/ui";

export default function Matches() {
  const [items, setItems] = useState<Match[]>([]); const [sort, setSort] = useState("score");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false); const [explaining, setExplaining] = useState<number | null>(null);
  const [needsProfile, setNeedsProfile] = useState(false); const [sources, setSources] = useState<Record<number, string>>({});

  const load = (s = sort) => api<{ items: Match[] }>(`/matches?sort=${s}`).then(r => setItems(r.items)).catch(e => setErr(e.message));
  useEffect(() => { load(); }, []); // eslint-disable-line react-hooks/exhaustive-deps

  async function run() {
    setBusy(true); setErr(""); setNeedsProfile(false);
    try { await post("/matches/run"); await load(); }
    catch (e) { const m = (e as Error).message; setErr(m); setNeedsProfile(m.includes("profile")); } finally { setBusy(false); }
  }
  async function explain(id: number) {
    setExplaining(id);
    try { const r = await post<{ explanation: string; source: string }>(`/matches/${id}/explain`);
      setItems(items.map(m => m.founder_id === id ? { ...m, explanation: r.explanation } : m)); setSources({ ...sources, [id]: r.source }); }
    catch (e) { setErr((e as Error).message); } finally { setExplaining(null); }
  }
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div><h1 className="text-xl font-semibold">Founder Matches</h1>
          <p className="text-sm text-navy-500">Scores are calculated by a fixed formula, not by an AI model.</p></div>
        <div className="flex gap-2">
          <select aria-label="Sort" value={sort} onChange={e => { setSort(e.target.value); load(e.target.value); }} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
            <option value="score">Most relevant</option><option value="name">Startup name</option></select>
          <Button onClick={run} loading={busy}><RefreshCw className="h-4 w-4" />{items.length ? "Re-run matching" : "Run matching"}</Button>
        </div>
      </div>
      {err && <Notice kind="error">{err} {needsProfile && <Link href="/profile" className="font-medium underline">Go to My Profile</Link>}</Notice>}
      {items.length === 0 && !err ? <Empty title="No matches yet" hint="Approve your profile, then run matching to rank founders for you." /> :
        <div className="space-y-4">
          {items.map(m => (
            <Card key={m.founder_id}>
              <div className="flex items-start justify-between gap-4">
                <div><Link href={`/founders/${m.founder_id}`} className="font-semibold hover:text-brand-700">{m.founder_name}</Link>
                  <p className="text-sm text-navy-500">{m.designation} · {m.startup_name} · {m.location}</p></div>
                <div className="text-right"><p className="text-2xl font-semibold text-brand-700">{Math.round(m.score)}</p><p className="text-xs text-navy-500">of 100</p></div>
              </div>
              <div className="mt-4 space-y-2">
                {m.factors.map(f => (
                  <div key={f.name} className="text-sm">
                    <div className="flex justify-between"><span>{f.name} <span className="text-xs text-navy-500">({Math.round(f.weight * 100)}%)</span></span>
                      {f.unknown ? <Badge tone="amber">Unknown</Badge> : <span className="text-xs text-navy-500">{Math.round(f.score * 100)}%</span>}</div>
                    <div className="mt-1 h-1.5 rounded bg-slate-100"><div className={`h-1.5 rounded ${f.unknown ? "bg-amber-300" : "bg-brand-600"}`} style={{ width: `${f.score * 100}%` }} /></div>
                    <p className="mt-0.5 text-xs text-navy-500">{f.evidence}</p>
                  </div>))}
              </div>
              <p className="mt-4 rounded-lg bg-slate-50 p-3 text-sm">{m.explanation}</p>
              <div className="mt-3 flex items-center justify-between">
                <Button variant="ghost" loading={explaining === m.founder_id} onClick={() => explain(m.founder_id)}><Wand2 className="h-4 w-4" />Write a clearer explanation</Button>
                {sources[m.founder_id] && <span className="text-xs text-navy-500">Written by: {sources[m.founder_id]}</span>}
              </div>
            </Card>))}
        </div>}
    </div>
  );
}
