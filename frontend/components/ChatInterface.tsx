"use client";

import { useState } from "react";
import { Send } from "lucide-react";
import { api, ApiError } from "@/lib/api";
import type { ChatMessage, Citation, ToolCallTrace } from "@/lib/types";

interface DisplayMessage extends ChatMessage {
  citations?: Citation[];
  toolCalls?: ToolCallTrace[];
}

const SUGGESTIONS = [
  "Why did Apple stock move today?",
  "Should I buy Tesla?",
  "Summarize Tesla news",
  "Compare Apple and Microsoft",
  "Explain today's market movement",
  "What documents mention Apple's Vision Pro?",
];

export function ChatInterface() {
  const [messages, setMessages] = useState<DisplayMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const send = async (text: string) => {
    const question = text.trim();
    if (!question || loading) return;

    const history = messages.map(({ role, content }) => ({ role, content }));
    setMessages((prev) => [...prev, { role: "user", content: question }]);
    setInput("");
    setLoading(true);
    setError(null);

    try {
      const response = await api.sendChatMessage(question, history);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: response.answer,
          citations: response.citations,
          toolCalls: response.tool_calls,
        },
      ]);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "The assistant failed to respond.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="flex h-[calc(100vh-220px)] flex-col rounded-lg border border-panelBorder bg-panel">
      <div className="flex-1 overflow-y-auto p-4">
        {messages.length === 0 && (
          <div>
            <p className="mb-3 text-sm text-muted">Try asking:</p>
            <div className="flex flex-wrap gap-2">
              {SUGGESTIONS.map((s) => (
                <button
                  key={s}
                  onClick={() => send(s)}
                  className="rounded-full border border-panelBorder px-3 py-1.5 text-xs text-gray-300 hover:border-accent hover:text-accent"
                >
                  {s}
                </button>
              ))}
            </div>
          </div>
        )}

        <div className="flex flex-col gap-4">
          {messages.map((m, i) => (
            <div key={i} className={`flex ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              <div
                className={`max-w-[85%] rounded-lg px-3.5 py-2.5 text-sm ${
                  m.role === "user" ? "bg-accent text-white" : "bg-black/30 text-gray-100"
                }`}
              >
                <p className="whitespace-pre-wrap">{m.content}</p>
                {m.toolCalls && m.toolCalls.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1">
                    {m.toolCalls.map((tc, j) => (
                      <span
                        key={j}
                        className="rounded bg-white/10 px-1.5 py-0.5 text-[10px] text-muted"
                        title={tc.output_summary}
                      >
                        🔧 {tc.tool}
                      </span>
                    ))}
                  </div>
                )}
                {m.citations && m.citations.length > 0 && (
                  <div className="mt-2 flex flex-col gap-1 border-t border-white/10 pt-2">
                    {m.citations.map((c, j) =>
                      c.url ? (
                        <a
                          key={j}
                          href={c.url}
                          target="_blank"
                          rel="noreferrer"
                          className="text-[11px] text-accent hover:underline"
                        >
                          [{j + 1}] {c.label}
                        </a>
                      ) : (
                        <span key={j} className="text-[11px] text-muted">
                          [{j + 1}] {c.label} ({c.source_type})
                        </span>
                      )
                    )}
                  </div>
                )}
              </div>
            </div>
          ))}
          {loading && <p className="text-xs text-muted">Assistant is thinking…</p>}
          {error && <p className="text-xs text-bearish">{error}</p>}
        </div>
      </div>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          send(input);
        }}
        className="flex items-center gap-2 border-t border-panelBorder p-3"
      >
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask about a stock, news, or filing…"
          className="flex-1 rounded-md border border-panelBorder bg-black/20 px-3 py-2 text-sm text-white outline-none placeholder:text-muted focus:border-accent"
        />
        <button
          type="submit"
          disabled={loading}
          className="flex items-center gap-1.5 rounded-md bg-accent px-3.5 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          <Send size={15} />
          Send
        </button>
      </form>
    </div>
  );
}
