import clsx from "clsx";
import type { Article } from "@/lib/types";

const SENTIMENT_STYLES: Record<string, string> = {
  positive: "bg-bullish/15 text-bullish",
  negative: "bg-bearish/15 text-bearish",
  neutral: "bg-white/10 text-muted",
};

export function NewsFeed({ articles }: { articles: Article[] }) {
  if (articles.length === 0) {
    return <p className="text-sm text-muted">No recent articles found for this ticker yet.</p>;
  }

  return (
    <ul className="flex flex-col divide-y divide-panelBorder/60">
      {articles.map((article) => (
        <li key={`${article.provider}-${article.id}-${article.url}`} className="py-3 first:pt-0 last:pb-0">
          <a
            href={article.url}
            target="_blank"
            rel="noreferrer"
            className="text-sm font-medium text-gray-100 hover:text-accent"
          >
            {article.title}
          </a>
          <div className="mt-1 flex flex-wrap items-center gap-2 text-xs text-muted">
            <span>{article.source_name}</span>
            <span>·</span>
            <span>{new Date(article.published_at).toLocaleString()}</span>
            {article.sentiment_label && (
              <span
                className={clsx(
                  "rounded px-1.5 py-0.5 text-[11px] font-medium capitalize",
                  SENTIMENT_STYLES[article.sentiment_label]
                )}
              >
                {article.sentiment_label}
                {article.sentiment_score != null ? ` ${article.sentiment_score.toFixed(2)}` : ""}
              </span>
            )}
            {article.tickers.slice(0, 4).map((t) => (
              <span key={t} className="rounded bg-white/5 px-1.5 py-0.5 text-[11px] text-gray-300">
                {t}
              </span>
            ))}
          </div>
        </li>
      ))}
    </ul>
  );
}
