"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { LineChart, MessageSquare, Upload } from "lucide-react";
import clsx from "clsx";

const LINKS = [
  { href: "/", label: "Dashboard", icon: LineChart },
  { href: "/chat", label: "AI Chat", icon: MessageSquare },
  { href: "/upload", label: "Upload Documents", icon: Upload },
];

export function NavBar() {
  const pathname = usePathname();

  return (
    <header className="border-b border-panelBorder bg-panel/60 backdrop-blur">
      <div className="mx-auto flex max-w-7xl items-center justify-between px-4 py-3">
        <div className="flex items-center gap-2">
          <span className="text-lg font-semibold tracking-tight text-white">Financial AI Assistant</span>
          <span className="rounded bg-accent/20 px-2 py-0.5 text-xs font-medium text-accent">research build</span>
        </div>
        <nav className="flex gap-1">
          {LINKS.map(({ href, label, icon: Icon }) => {
            const active = pathname === href;
            return (
              <Link
                key={href}
                href={href}
                className={clsx(
                  "flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm transition-colors",
                  active ? "bg-accent/20 text-accent" : "text-muted hover:bg-white/5 hover:text-white"
                )}
              >
                <Icon size={16} />
                {label}
              </Link>
            );
          })}
        </nav>
      </div>
    </header>
  );
}
