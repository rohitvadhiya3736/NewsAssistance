import { TrendingDown, TrendingUp } from "lucide-react";
import type { PredictionResponse } from "@/lib/types";

export function PredictionCard({ prediction }: { prediction: PredictionResponse }) {
  const isUp = prediction.direction === "up";
  return (
    <div>
      <div className="flex items-center gap-3">
        <div
          className={`flex h-12 w-12 items-center justify-center rounded-full ${
            isUp ? "bg-bullish/15 text-bullish" : "bg-bearish/15 text-bearish"
          }`}
        >
          {isUp ? <TrendingUp size={22} /> : <TrendingDown size={22} />}
        </div>
        <div>
          <p className={`text-xl font-bold capitalize ${isUp ? "text-bullish" : "text-bearish"}`}>
            {prediction.direction}
          </p>
          <p className="text-xs text-muted">next session · {prediction.prediction_date}</p>
        </div>
        <div className="ml-auto text-right">
          <p className="text-2xl font-bold text-white">{(prediction.confidence * 100).toFixed(0)}%</p>
          <p className="text-xs text-muted">confidence</p>
        </div>
      </div>

      <div className="mt-3 h-2 w-full overflow-hidden rounded-full bg-white/5">
        <div className="h-full bg-bullish" style={{ width: `${prediction.probability_up * 100}%` }} />
      </div>
      <div className="mt-1 flex justify-between text-[11px] text-muted">
        <span>P(up) {(prediction.probability_up * 100).toFixed(0)}%</span>
        <span>P(down) {(prediction.probability_down * 100).toFixed(0)}%</span>
      </div>

      <p className="mt-3 text-[11px] text-muted">
        model: <span className="text-gray-300">{prediction.model_version}</span>
      </p>
      <p className="mt-2 rounded-md border border-panelBorder/60 bg-black/20 px-2.5 py-2 text-[11px] text-muted">
        {prediction.disclaimer}
      </p>
    </div>
  );
}
