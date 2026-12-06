import type { Config } from "tailwindcss";
const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: { extend: { colors: { navy: { 900: "#0b1530", 700: "#1e2a4a", 500: "#4a5578" }, brand: { 600: "#4f46e5", 700: "#4338ca", 50: "#eef2ff" } } } },
  plugins: [],
};
export default config;
