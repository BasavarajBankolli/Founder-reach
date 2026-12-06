import "./globals.css";
import type { Metadata } from "next";
export const metadata: Metadata = { title: "FounderReach", description: "Find the right founders. Start meaningful conversations." };
export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (<html lang="en"><body>{children}</body></html>);
}
