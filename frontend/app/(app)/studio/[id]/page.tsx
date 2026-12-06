"use client";
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Copy, Eye, Pencil, RefreshCw, Save, Send } from "lucide-react";
import { api, post, put } from "@/lib/api";
import { STATUS, TONE, fmt } from "@/lib/status";
import type { DraftDetail } from "@/lib/types";
import { Badge, Button, Card, Input, Notice } from "@/components/ui";

export default function Editor() {
  const { id } = useParams<{ id: string }>();
  const [d, setD] = useState<DraftDetail | null>(null); const [subject, setSubject] = useState(""); const [body, setBody] = useState("");
  const [preview, setPreview] = useState(false); const [confirmRegen, setConfirmRegen] = useState(false);
  const [msg, setMsg] = useState<{ kind: "error" | "success" | "info"; text: string } | null>(null);
  const [notes, setNotes] = useState<string[]>([]); const [busy, setBusy] = useState("");
  const load = () => api<DraftDetail>(`/emails/${id}`).then(r => { setD(r); setSubject(r.subject); setBody(r.body); }).catch(e => setMsg({ kind: "error", text: e.message }));
  useEffect(() => { load(); try { setNotes(JSON.parse(sessionStorage.getItem(`notes:${id}`) ?? "[]")); } catch { /* ignore */ } }, [id]); // eslint-disable-line react-hooks/exhaustive-deps
  const words = body.trim() ? body.trim().split(/\s+/).length : 0; const okLen = words >= 80 && words <= 130;
  const dirty = d && (subject !== d.subject || body !== d.body);

  async function run(name: string, fn: () => Promise<void>) { setBusy(name); setMsg(null); try { await fn(); } catch (e) { setMsg({ kind: "error", text: (e as Error).message }); } finally { setBusy(""); } }
  const save = () => run("save", async () => { await put(`/emails/${id}`, { subject, body }); await load(); setMsg({ kind: "success", text: "Draft saved." }); });
  const regen = () => run("regen", async () => { setConfirmRegen(false);
    const r = await post<{ notes: string[] }>("/emails/generate", { founder_id: d!.founder_id, draft_id: d!.id }); setNotes(r.notes); await load(); setMsg({ kind: "success", text: "New draft generated." }); });
  const copy = () => run("copy", async () => { await navigator.clipboard.writeText(`Subject: ${subject}\n\n${body}`); setMsg({ kind: "success", text: "Copied to clipboard." }); });
  const send = () => run("send", async () => {
    if (dirty) await put(`/emails/${id}`, { subject, body });
    const r = await post<{ sent_to: string; mode: string }>(`/emails/${id}/test-send`); await load();
    setMsg({ kind: "success", text: r.mode === "smtp" ? `Test email sent to ${r.sent_to} (your own address). Nothing was sent to the founder.` : `SMTP is not configured, so the test email was saved to the local outbox folder instead. Nothing was sent to anyone.` }); });

  if (!d) return msg ? <Notice kind={msg.kind}>{msg.text}</Notice> : <p className="text-sm text-navy-500">Loading…</p>;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-start justify-between gap-3">
        <div><Link href="/studio" className="text-xs text-brand-600">← Email Studio</Link>
          <h1 className="text-xl font-semibold">Email to {d.founder_name}</h1><p className="text-sm text-navy-500">{d.startup_name}</p></div>
        <div className="flex items-center gap-2"><Badge tone={TONE[d.status]}>{STATUS[d.status]}</Badge>
          <Badge>{d.generated_by === "template" ? "Template draft" : `Written by ${d.generated_by}`}</Badge></div>
      </div>
      {msg && <Notice kind={msg.kind}>{msg.text}</Notice>}
      {notes.map((n, i) => <Notice key={i} kind="info">{n}</Notice>)}
      <Card className="space-y-3">
        {preview ? <div className="rounded-lg bg-slate-50 p-4 text-sm"><p className="mb-3 font-medium">{subject}</p><p className="whitespace-pre-wrap">{body}</p></div> : <>
          <label className="block"><span className="text-sm font-medium">Subject</span><Input maxLength={150} value={subject} onChange={e => setSubject(e.target.value)} /></label>
          <label className="block"><span className="text-sm font-medium">Body</span>
            <textarea rows={14} value={body} onChange={e => setBody(e.target.value)} className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-600" /></label></>}
        <p className={`text-xs ${okLen ? "text-emerald-700" : "text-amber-700"}`}>{words} words · aim for 80 to 130{dirty ? " · unsaved changes" : ""}</p>
        <div className="flex flex-wrap gap-2">
          <Button onClick={save} loading={busy === "save"} disabled={!dirty}><Save className="h-4 w-4" />Save draft</Button>
          <Button variant="ghost" onClick={() => setPreview(!preview)}>{preview ? <><Pencil className="h-4 w-4" />Edit</> : <><Eye className="h-4 w-4" />Preview</>}</Button>
          <Button variant="ghost" onClick={copy} loading={busy === "copy"}><Copy className="h-4 w-4" />Copy</Button>
          {confirmRegen ? <><Button onClick={regen} loading={busy === "regen"}>Replace my text</Button><Button variant="ghost" onClick={() => setConfirmRegen(false)}>Cancel</Button></> :
            <Button variant="ghost" onClick={() => dirty ? setConfirmRegen(true) : regen()} loading={busy === "regen"}><RefreshCw className="h-4 w-4" />Regenerate</Button>}
          <Button variant="ghost" onClick={send} loading={busy === "send"} className="ml-auto"><Send className="h-4 w-4" />Send test to myself</Button>
        </div>
        <p className="text-xs text-navy-500">Test emails always go to your own account address. There is no way to send to a founder from this app.</p>
      </Card>
      <Card><h2 className="mb-2 font-medium">Activity</h2><ul className="space-y-1 text-sm">
        {d.events.map((e, i) => <li key={i} className="flex justify-between"><span>{e.kind.replace(/_/g, " ")}{e.detail && <span className="text-navy-500"> · {e.detail}</span>}</span><span className="text-xs text-navy-500">{fmt(e.at)}</span></li>)}</ul></Card>
    </div>
  );
}
