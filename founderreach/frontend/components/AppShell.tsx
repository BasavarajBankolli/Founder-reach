"use client";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Compass, KanbanSquare, LayoutDashboard, LogOut, Mail, Settings, Sparkles, UserRound } from "lucide-react";
import { api, post } from "@/lib/api";

const NAV = [
  { href: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
  { href: "/profile", label: "My Profile", icon: UserRound },
  { href: "/discover", label: "Discover Startups", icon: Compass },
  { href: "/matches", label: "Founder Matches", icon: Sparkles },
  { href: "/studio", label: "Email Studio", icon: Mail },
  { href: "/tracker", label: "Outreach Tracker", icon: KanbanSquare },
  { href: "/settings", label: "Settings", icon: Settings },
];

export default function AppShell({ children }: { children: React.ReactNode }) {
  const path = usePathname(); const router = useRouter();
  const [user, setUser] = useState<{ email: string } | null>(null);
  useEffect(() => {
    api<{ email: string }>("/auth/me").then(setUser).catch(() => router.replace("/login"));
  }, [router]);
  if (!user) return <div className="p-10 text-sm text-navy-500">Loading…</div>;
  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-60 shrink-0 flex-col border-r border-slate-200 bg-white p-4 md:flex">
        <div className="mb-6 px-2"><p className="text-lg font-semibold">FounderReach</p>
          <p className="text-xs text-navy-500">Meaningful conversations</p></div>
        <nav className="flex flex-1 flex-col gap-1">
          {NAV.map(({ href, label, icon: Icon }) => (
            <Link key={href} href={href} className={`flex items-center gap-2 rounded-lg px-3 py-2 text-sm ${path.startsWith(href) ? "bg-brand-50 font-medium text-brand-700" : "text-navy-700 hover:bg-slate-50"}`}>
              <Icon className="h-4 w-4" />{label}</Link>))}
        </nav>
        <div className="border-t border-slate-200 pt-3">
          <p className="truncate px-2 text-xs text-navy-500">{user.email}</p>
          <button onClick={async () => { await post("/auth/logout"); router.replace("/login"); }}
            className="mt-2 flex w-full items-center gap-2 rounded-lg px-3 py-2 text-sm text-navy-700 hover:bg-slate-50">
            <LogOut className="h-4 w-4" />Log out</button>
        </div>
      </aside>
      <div className="flex min-w-0 flex-1 flex-col">
        <nav className="flex gap-1 overflow-x-auto border-b border-slate-200 bg-white p-2 md:hidden">
          {NAV.map(({ href, label }) => <Link key={href} href={href} className={`whitespace-nowrap rounded-lg px-3 py-1.5 text-sm ${path.startsWith(href) ? "bg-brand-50 text-brand-700" : "text-navy-700"}`}>{label}</Link>)}
        </nav>
        <main className="mx-auto w-full max-w-5xl flex-1 p-6">{children}</main>
      </div>
    </div>
  );
}
