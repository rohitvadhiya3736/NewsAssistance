"use client";

import { PieChart, Pie, Cell, ResponsiveContainer } from "recharts";
import type { TickerSentimentSummary } from "@/lib/types";

const COLORS = { positive: "#22c55e", neutral: "#8b93a7", negative: "#ef4444" };

export function SentimentGauge({ sentiment }: { sentiment: TickerSentimentSummary }) {
  const data = [
    { name: "Positive", value: sentiment.positive_count, color: COLORS.positive },
    { name: "Neutral", value: sentiment.neutral_count, color: COLORS.neutral },
    { name: "Negative", value: sentiment.negative_count, color: COLORS.negative },
  ];
  const total = sentiment.article_count || 1;

  // Map avg score [-1, 1] to a 0-180 degree needle angle for the gauge label.
  const score = sentiment.avg_sentiment_score;
  const labelColor =
    sentiment.label === "positive" ? "text-bullish" : sentiment.label === "negative" ? "text-bearish" : "text-muted";

  return (
    <div className="flex items-center gap-4">
      <div className="h-32 w-32 shrink-0">
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={data}
              dataKey="value"
              innerRadius={38}
              outerRadius={56}
              startAngle={90}
              endAngle={-270}
              stroke="none"
            >
              {data.map((entry) => (
                <Cell key={entry.name} fill={entry.color} />
              ))}
            </Pie>
          </PieChart>
        </ResponsiveContainer>
      </div>
      <div>
        <p className={`text-2xl font-bold capitalize ${labelColor}`}>{sentiment.label}</p>
        <p className="text-sm text-muted">avg score {score.toFixed(2)} (-1 to +1)</p>
        <p className="mt-2 text-xs text-muted">
          {sentiment.positive_count} positive · {sentiment.neutral_count} neutral · {sentiment.negative_count}{" "}
          negative
        </p>
        <p className="text-xs text-muted">
          across {total} articles · window ends {new Date(sentiment.window_end).toLocaleTimeString()}
        </p>
      </div>
    </div>
  );
}
