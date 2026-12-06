import { Loader2 } from "lucide-react";
import React from "react";

export function Button({ variant = "primary", loading, className = "", children, ...p }:
  React.ButtonHTMLAttributes<HTMLButtonElement> & { variant?: "primary" | "ghost"; loading?: boolean }) {
  const base = "inline-flex items-center justify-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition disabled:opacity-50 disabled:cursor-not-allowed";
  const v = variant === "primary" ? "bg-brand-600 text-white hover:bg-brand-700" : "border border-slate-200 bg-white text-navy-900 hover:bg-slate-50";
  return <button {...p} disabled={p.disabled || loading} className={`${base} ${v} ${className}`}>
    {loading && <Loader2 className="h-4 w-4 animate-spin" />}{children}</button>;
}
export const Card = ({ className = "", children }: { className?: string; children: React.ReactNode }) =>
  <div className={`rounded-xl border border-slate-200 bg-white p-5 ${className}`}>{children}</div>;
export const Badge = ({ children, tone = "slate" }: { children: React.ReactNode; tone?: "slate" | "green" | "amber" | "indigo" }) => {
  const t = { slate: "bg-slate-100 text-slate-700", green: "bg-emerald-50 text-emerald-700", amber: "bg-amber-50 text-amber-700", indigo: "bg-brand-50 text-brand-700" }[tone];
  return <span className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${t}`}>{children}</span>;
};
export const Notice = ({ kind, children }: { kind: "error" | "success" | "info"; children: React.ReactNode }) => {
  const c = { error: "border-red-200 bg-red-50 text-red-800", success: "border-emerald-200 bg-emerald-50 text-emerald-800", info: "border-brand-50 bg-brand-50 text-brand-700" }[kind];
  return <div role="status" className={`rounded-lg border px-4 py-3 text-sm ${c}`}>{children}</div>;
};
export const Empty = ({ title, hint, action }: { title: string; hint: string; action?: React.ReactNode }) =>
  <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
    <p className="font-medium">{title}</p><p className="mt-1 text-sm text-navy-500">{hint}</p>
    {action && <div className="mt-4 flex justify-center">{action}</div>}</div>;
export const Input = (p: React.InputHTMLAttributes<HTMLInputElement>) =>
  <input {...p} className={`w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm outline-none focus:border-brand-600 ${p.className ?? ""}`} />;
