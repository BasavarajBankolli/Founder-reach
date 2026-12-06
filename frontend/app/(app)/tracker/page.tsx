"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Search } from "lucide-react";
import { api } from "@/lib/api";
import { STATUS, fmt } from "@/lib/status";
import type { Draft } from "@/lib/types";
import { Badge, Empty, Input, Notice } from "@/components/ui";

const MANUAL = ["drafted", "contacted", "replied", "archived"];

export default function Tracker() {
  const [items, setItems] = useState<Draft[]>([]); const [q, setQ] = useState(""); const [status, setStatus] = useState("");
  const [err, setErr] = useState(""); const [loading, setLoading] = useState(true);
  useEffect(() => { const s = new URLSearchParams(window.location.search).get("status"); if (s) setStatus(s); }, []);
  const load = useCallback(() => {
    api<{ items: Draft[] }>(`/emails?${new URLSearchParams({ q, status })}`).then(r => setItems(r.items)).catch(e => setErr(e.message)).finally(() => setLoading(false));
  }, [q, status]);
  useEffect(() => { const t = setTimeout(load, 250); return () => clearTimeout(t); }, [load]);
  async function change(id: number, s: string) {
    setErr("");
    try { await api(`/emails/${id}/status`, { method: "PATCH", body: JSON.stringify({ status: s }) }); load(); } catch (e) { setErr((e as Error).message); }
  }
  return (
    <div className="space-y-5">
      <div><h1 className="text-xl font-semibold">Outreach Tracker</h1>
        <p className="text-sm text-navy-500">&quot;Contacted&quot; and &quot;Replied&quot; are statuses you set yourself. FounderReach never emails founders and cannot detect opens or replies.</p></div>
      <div className="flex flex-wrap gap-2">
        <div className="relative min-w-[200px] flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-navy-500" />
          <Input className="pl-9" placeholder="Search founder, startup or subject" value={q} onChange={e => setQ(e.target.value)} /></div>
        <select aria-label="Status filter" value={status} onChange={e => setStatus(e.target.value)} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
          <option value="">All statuses</option>{Object.entries(STATUS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select>
      </div>
      {err && <Notice kind="error">{err}</Notice>}
      {loading ? <p className="text-sm text-navy-500">Loading…</p> : items.length === 0 ?
        <Empty title="Nothing here yet" hint="Draft an email in Email Studio and it will appear in this tracker." action={<Link href="/studio" className="text-sm font-medium text-brand-600">Open Email Studio</Link>} /> :
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white"><table className="w-full text-left text-sm">
          <thead className="border-b border-slate-200 text-xs text-navy-500"><tr>{["Founder", "Startup", "Subject", "Created", "Status", "Last activity"].map(h => <th key={h} className="px-4 py-3 font-medium">{h}</th>)}</tr></thead>
          <tbody>{items.map(d => <tr key={d.id} className="border-b border-slate-100 last:border-0">
            <td className="px-4 py-3 font-medium">{d.founder_name}</td><td className="px-4 py-3">{d.startup_name}</td>
            <td className="px-4 py-3"><Link href={`/studio/${d.id}`} className="text-brand-600">{d.subject}</Link></td>
            <td className="px-4 py-3 text-xs text-navy-500">{fmt(d.created_at)}</td>
            <td className="px-4 py-3">{d.status === "test_sent" && <div className="mb-1"><Badge tone="indigo">Test sent</Badge></div>}
              <select aria-label="Set status" value={MANUAL.includes(d.status) ? d.status : ""} onChange={e => change(d.id, e.target.value)} className="rounded border border-slate-200 bg-white px-2 py-1 text-xs">
                {!MANUAL.includes(d.status) && <option value="" disabled>Set status…</option>}{MANUAL.map(s => <option key={s} value={s}>{STATUS[s]}</option>)}</select></td>
            <td className="px-4 py-3 text-xs text-navy-500">{fmt(d.last_activity)}</td></tr>)}</tbody></table></div>}
    </div>
  );
}
