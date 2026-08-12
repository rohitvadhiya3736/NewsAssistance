import { ChatInterface } from "@/components/ChatInterface";

export default function ChatPage() {
  return (
    <div className="flex flex-col gap-3">
      <div>
        <h1 className="text-xl font-semibold text-white">AI Research Chat</h1>
        <p className="text-sm text-muted">
          Ask about news, quotes, technical indicators, fundamentals, filings, sentiment, or next-session
          predictions. The agent decides which tools to call before answering.
        </p>
      </div>
      <ChatInterface />
    </div>
  );
}
