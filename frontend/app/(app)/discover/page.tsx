"use client";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { Bookmark, BookmarkCheck, ExternalLink, MapPin, Search } from "lucide-react";
import { api, post } from "@/lib/api";
import type { Startup } from "@/lib/types";
import { Badge, Card, Empty, Input, Notice } from "@/components/ui";

const Select = ({ value, onChange, label, options }: { value: string; onChange: (v: string) => void; label: string; options: string[] }) => (
  <select aria-label={label} value={value} onChange={e => onChange(e.target.value)} className="rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm">
    <option value="">{label}</option>{options.map(o => <option key={o}>{o}</option>)}</select>);

export default function Discover() {
  const [items, setItems] = useState<Startup[]>([]); const [total, setTotal] = useState(0);
  const [q, setQ] = useState(""); const [industry, setIndustry] = useState(""); const [location, setLocation] = useState("");
  const [stage, setStage] = useState(""); const [skill, setSkill] = useState("");
  const [opts, setOpts] = useState({ industries: [] as string[], locations: [] as string[], stages: [] as string[] });
  const [saved, setSaved] = useState<number[]>([]); const [err, setErr] = useState(""); const [loading, setLoading] = useState(true);

  useEffect(() => {
    api<typeof opts>("/filters").then(setOpts).catch(() => {});
    api<{ startup_ids: number[] }>("/saved").then(r => setSaved(r.startup_ids)).catch(() => {});
  }, []);
  const fetchList = useCallback(() => {
    setLoading(true); setErr("");
    const qs = new URLSearchParams({ q, industry, location, stage, skill });
    api<{ total: number; items: Startup[] }>(`/startups?${qs}`).then(r => { setItems(r.items); setTotal(r.total); })
      .catch(e => setErr(e.message)).finally(() => setLoading(false));
  }, [q, industry, location, stage, skill]);
  useEffect(() => { const t = setTimeout(fetchList, 250); return () => clearTimeout(t); }, [fetchList]);

  async function toggle(id: number) {
    const on = saved.includes(id);
    try { on ? await api(`/saved/${id}`, { method: "DELETE" }) : await post(`/saved/${id}`); setSaved(on ? saved.filter(x => x !== id) : [...saved, id]); }
    catch (e) { setErr((e as Error).message); }
  }
  return (
    <div className="space-y-5">
      <div><h1 className="text-xl font-semibold">Discover Startups</h1>
        <p className="text-sm text-navy-500">{total} startups in our hand-sourced database. Every record links to its source.</p></div>
      <div className="flex flex-wrap gap-2">
        <div className="relative min-w-[200px] flex-1"><Search className="absolute left-3 top-2.5 h-4 w-4 text-navy-500" />
          <Input className="pl-9" placeholder="Search name or description" value={q} onChange={e => setQ(e.target.value)} /></div>
        <Select label="All industries" value={industry} onChange={setIndustry} options={opts.industries} />
        <Select label="All locations" value={location} onChange={setLocation} options={opts.locations} />
        <Select label="All stages" value={stage} onChange={setStage} options={opts.stages} />
        <Input className="w-36" placeholder="Skill, e.g. Go" value={skill} onChange={e => setSkill(e.target.value)} />
      </div>
      {err && <Notice kind="error">{err}</Notice>}
      {loading ? <p className="text-sm text-navy-500">Loading…</p> : items.length === 0 ?
        <Empty title="No startups match" hint="Try clearing a filter or searching a different word." /> :
        <div className="grid gap-4 md:grid-cols-2">
          {items.map(s => (
            <Card key={s.id} className="flex flex-col gap-3">
              <div className="flex items-start justify-between gap-2">
                <div><h2 className="font-semibold">{s.name}</h2>
                  <p className="mt-0.5 flex items-center gap-1 text-xs text-navy-500"><MapPin className="h-3 w-3" />{s.location}</p></div>
                <button aria-label={saved.includes(s.id) ? "Remove bookmark" : "Bookmark"} onClick={() => toggle(s.id)} className="text-brand-600">
                  {saved.includes(s.id) ? <BookmarkCheck className="h-5 w-5" /> : <Bookmark className="h-5 w-5" />}</button>
              </div>
              <div className="flex flex-wrap gap-1.5"><Badge tone="indigo">{s.industry}</Badge><Badge>{s.stage === "unknown" ? "Stage unknown" : s.stage}</Badge></div>
              <p className="text-sm text-navy-700">{s.description}</p>
              <div className="text-sm"><p className="text-xs font-medium uppercase tracking-wide text-navy-500">Founders</p>
                {s.founders.map(f => <p key={f.id}><Link href={`/founders/${f.id}`} className="hover:text-brand-700">{f.name}</Link> <span className="text-navy-500">· {f.designation}</span></p>)}</div>
              <div className="mt-auto flex items-center justify-between border-t border-slate-100 pt-3 text-xs text-navy-500">
                <span>Verified {s.last_verified_at ? new Date(s.last_verified_at).toLocaleDateString() : "unknown"}</span>
                <a href={s.source_url} target="_blank" rel="noreferrer" className="inline-flex items-center gap-1 text-brand-600">Source <ExternalLink className="h-3 w-3" /></a>
              </div>
            </Card>))}
        </div>}
    </div>
  );
}
