"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import { STATUS } from "@/lib/status";
import type { Match, Stats } from "@/lib/types";
import { Badge, Card, Empty, Notice } from "@/components/ui";

export default function Dashboard() {
  const [stats, setStats] = useState<Stats | null>(null); const [approved, setApproved] = useState<boolean | null>(null);
  const [top, setTop] = useState<Match[]>([]); const [err, setErr] = useState("");
  useEffect(() => {
    Promise.all([api<Stats>("/outreach/stats"), api<{ approved: boolean }>("/profile"), api<{ items: Match[] }>("/matches")])
      .then(([s, p, m]) => { setStats(s); setApproved(p.approved); setTop(m.items.slice(0, 3)); }).catch(e => setErr(e.message));
  }, []);
  return (
    <div className="space-y-5">
      <div><h1 className="text-xl font-semibold">Dashboard</h1><p className="text-sm text-navy-500">Your outreach at a glance. Numbers come only from actions recorded in the app.</p></div>
      {err && <Notice kind="error">{err}</Notice>}
      {approved === false && <Notice kind="info">Your profile isn&apos;t approved yet. <Link href="/profile" className="font-medium underline">Complete it</Link> to unlock matching and emails.</Notice>}
      {stats && <div className="grid grid-cols-2 gap-3 md:grid-cols-5">
        {Object.entries(stats.by_status).map(([k, v]) => <Link key={k} href={`/tracker?status=${k}`}><Card className="hover:border-brand-600"><p className="text-2xl font-semibold">{v}</p><p className="text-xs text-navy-500">{STATUS[k]}</p></Card></Link>)}
      </div>}
      {stats && <p className="text-sm text-navy-500">{stats.total} drafts in total · {stats.test_sends} test sends to yourself. FounderReach never emails founders, and cannot know whether anyone opened or replied unless you record it.</p>}
      <div><h2 className="mb-2 font-medium">Top matches</h2>
        {top.length === 0 ? <Empty title="No matches yet" hint="Approve your profile and run matching." action={<Link href="/matches" className="text-sm font-medium text-brand-600">Go to Founder Matches</Link>} /> :
          <div className="grid gap-3 md:grid-cols-3">{top.map(m => <Link key={m.founder_id} href={`/founders/${m.founder_id}`}><Card className="hover:border-brand-600">
            <div className="flex justify-between"><p className="font-medium">{m.founder_name}</p><Badge tone="indigo">{Math.round(m.score)}/100</Badge></div>
            <p className="text-sm text-navy-500">{m.startup_name}</p></Card></Link>)}</div>}
      </div>
    </div>
  );
}
