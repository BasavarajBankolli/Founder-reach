"use client";
import { useEffect, useRef, useState } from "react";
import { FileUp } from "lucide-react";
import { api, put } from "@/lib/api";
import type { Profile } from "@/lib/types";
import { Badge, Button, Card, Input, Notice } from "@/components/ui";

const EMPTY: Profile = { name: "", education: [], skills: [], languages: [], experience: [], projects: [],
  interests: [], industries: [], locations: [], desired_roles: [], career_goals: "" };
type ListKey = Exclude<keyof Profile, "name" | "career_goals">;
const FIELDS: { key: ListKey; label: string; hint: string; lines?: boolean }[] = [
  { key: "education", label: "Education", hint: "One per line", lines: true },
  { key: "languages", label: "Programming languages", hint: "Comma separated" },
  { key: "skills", label: "Skills & tools", hint: "Comma separated" },
  { key: "experience", label: "Work experience", hint: "One per line", lines: true },
  { key: "projects", label: "Projects", hint: "One per line", lines: true },
  { key: "interests", label: "Interests", hint: "Comma separated" },
  { key: "industries", label: "Preferred industries", hint: "e.g. Fintech, SaaS, Developer Tools" },
  { key: "locations", label: "Preferred locations", hint: "e.g. Bengaluru, Remote" },
  { key: "desired_roles", label: "Desired roles", hint: "e.g. Backend Engineer" },
];
const toList = (s: string, lines?: boolean) => s.split(lines ? "\n" : /[,\n]/).map(x => x.trim()).filter(Boolean);

export default function ProfilePage() {
  const [p, setP] = useState<Profile>(EMPTY);
  const [raw, setRaw] = useState<Record<string, string>>({});
  const [approved, setApproved] = useState(false);
  const [method, setMethod] = useState("");
  const [msg, setMsg] = useState<{ kind: "error" | "success" | "info"; text: string } | null>(null);
  const [parsing, setParsing] = useState(false); const [saving, setSaving] = useState(false);
  const file = useRef<HTMLInputElement>(null);

  const load = (prof: Profile) => {
    setP(prof);
    setRaw(Object.fromEntries(FIELDS.map(f => [f.key, prof[f.key].join(f.lines ? "\n" : ", ")])));
  };
  useEffect(() => { api<{ approved: boolean; profile: Profile }>("/profile").then(r => { load(r.profile); setApproved(r.approved); }).catch(e => setMsg({ kind: "error", text: e.message })); }, []);

  async function upload(f: File) {
    setMsg(null); setParsing(true);
    const fd = new FormData(); fd.append("file", f);
    try {
      const r = await api<{ profile: Profile; method: string }>("/profile/parse", { method: "POST", body: fd });
      load(r.profile); setMethod(r.method); setApproved(false);
      setMsg({ kind: "info", text: "Extracted from your resume. Please review every field before saving. Nothing is saved yet." });
    } catch (e) { setMsg({ kind: "error", text: (e as Error).message }); } finally { setParsing(false); }
  }
  async function save() {
    setSaving(true); setMsg(null);
    const body = { ...p, ...Object.fromEntries(FIELDS.map(f => [f.key, toList(raw[f.key] ?? "", f.lines)])) };
    try { const r = await put<{ profile: Profile }>("/profile", body); load(r.profile); setApproved(true); setMsg({ kind: "success", text: "Profile approved and saved." }); }
    catch (e) { setMsg({ kind: "error", text: (e as Error).message }); } finally { setSaving(false); }
  }

  return (
    <div className="space-y-5">
      <div className="flex items-center justify-between">
        <div><h1 className="text-xl font-semibold">My Profile</h1>
          <p className="text-sm text-navy-500">Your approved profile is what matching and emails are built from.</p></div>
        <Badge tone={approved ? "green" : "amber"}>{approved ? "Approved" : "Not approved yet"}</Badge>
      </div>
      <Card className="flex flex-wrap items-center justify-between gap-3">
        <div><p className="font-medium">Upload your resume (PDF, max 2 MB)</p>
          <p className="text-sm text-navy-500">{parsing ? "Reading your resume. A local model can take up to a minute." : "Or fill the form below by hand."}</p></div>
        <input ref={file} type="file" accept="application/pdf" hidden onChange={e => e.target.files?.[0] && upload(e.target.files[0])} />
        <Button variant="ghost" loading={parsing} onClick={() => file.current?.click()}><FileUp className="h-4 w-4" />Choose PDF</Button>
      </Card>
      {method && <p className="text-xs text-navy-500">Extraction method: <b>{method === "regex" ? "rule-based (no AI model used)" : method}</b></p>}
      {msg && <Notice kind={msg.kind}>{msg.text}</Notice>}
      <Card className="space-y-4">
        <label className="block"><span className="text-sm font-medium">Full name</span>
          <Input value={p.name} onChange={e => setP({ ...p, name: e.target.value })} /></label>
        {FIELDS.map(f => (
          <label key={f.key} className="block"><span className="text-sm font-medium">{f.label}</span>
            <span className="ml-2 text-xs text-navy-500">{f.hint}</span>
            <textarea rows={f.lines ? 3 : 2} value={raw[f.key] ?? ""} onChange={e => setRaw({ ...raw, [f.key]: e.target.value })}
              className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-600" /></label>))}
        <label className="block"><span className="text-sm font-medium">Career goals</span>
          <textarea rows={3} maxLength={600} value={p.career_goals} onChange={e => setP({ ...p, career_goals: e.target.value })}
            className="mt-1 w-full rounded-lg border border-slate-200 px-3 py-2 text-sm outline-none focus:border-brand-600" /></label>
        <Button onClick={save} loading={saving}>Approve & save profile</Button>
      </Card>
    </div>
  );
}
