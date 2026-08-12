import type { Metadata } from "next";
import "./globals.css";
import { NavBar } from "@/components/NavBar";

export const metadata: Metadata = {
  title: "Financial AI Assistant",
  description: "AI-powered market news, sentiment, and price-direction research dashboard.",
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-background text-gray-100 antialiased">
        <NavBar />
        <main className="mx-auto max-w-7xl px-4 py-6">{children}</main>
        <footer className="mx-auto max-w-7xl px-4 pb-8 pt-4 text-xs text-muted">
          Research/educational tool only. Sentiment scores, RAG answers, and ML predictions are not
          financial advice.
        </footer>
      </body>
    </html>
  );
}
