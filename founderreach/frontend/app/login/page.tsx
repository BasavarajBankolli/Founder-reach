"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { post } from "@/lib/api";
import { Button, Card, Input, Notice } from "@/components/ui";

export default function Login() {
  const router = useRouter();
  const [mode, setMode] = useState<"login" | "signup">("login");
  const [email, setEmail] = useState(""); const [password, setPassword] = useState(""); const [name, setName] = useState("");
  const [err, setErr] = useState(""); const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent) {
    e.preventDefault(); setErr(""); setBusy(true);
    try {
      await post(mode === "login" ? "/auth/login" : "/auth/signup", mode === "login" ? { email, password } : { email, password, name });
      router.replace("/dashboard");
    } catch (x) { setErr((x as Error).message); } finally { setBusy(false); }
  }
  return (
    <div className="flex min-h-screen items-center justify-center p-6">
      <div className="w-full max-w-sm">
        <h1 className="text-2xl font-semibold">FounderReach</h1>
        <p className="mb-6 mt-1 text-sm text-navy-500">Find the right founders. Start meaningful conversations.</p>
        <Card>
          <form onSubmit={submit} className="space-y-3">
            {mode === "signup" && <Input placeholder="Your name" value={name} onChange={e => setName(e.target.value)} />}
            <Input type="email" required placeholder="Email" value={email} onChange={e => setEmail(e.target.value)} />
            <Input type="password" required minLength={8} placeholder="Password (min 8 characters)" value={password} onChange={e => setPassword(e.target.value)} />
            {err && <Notice kind="error">{err}</Notice>}
            <Button type="submit" loading={busy} className="w-full">{mode === "login" ? "Log in" : "Create account"}</Button>
          </form>
          <button className="mt-4 text-sm text-brand-600" onClick={() => { setMode(mode === "login" ? "signup" : "login"); setErr(""); }}>
            {mode === "login" ? "New here? Create an account" : "Have an account? Log in"}</button>
        </Card>
      </div>
    </div>
  );
}
