import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        background: "#0b0e14",
        panel: "#12161f",
        panelBorder: "#1f2530",
        accent: "#3b82f6",
        bullish: "#22c55e",
        bearish: "#ef4444",
        muted: "#8b93a7",
      },
    },
  },
  plugins: [],
};

export default config;
