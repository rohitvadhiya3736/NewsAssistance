import type { TechnicalIndicators } from "@/lib/types";

function Metric({ label, value }: { label: string; value: number | null | undefined }) {
  return (
    <div className="flex flex-col rounded-md border border-panelBorder/60 bg-black/20 px-3 py-2">
      <span className="text-[11px] uppercase tracking-wide text-muted">{label}</span>
      <span className="text-sm font-semibold text-white">{value != null ? value.toFixed(2) : "—"}</span>
    </div>
  );
}

export function TechnicalIndicatorsPanel({ indicators }: { indicators: TechnicalIndicators }) {
  const rsi = indicators.rsi_14;
  const rsiState = rsi == null ? null : rsi >= 70 ? "Overbought" : rsi <= 30 ? "Oversold" : "Neutral";

  return (
    <div>
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-4">
        <Metric label="RSI (14)" value={indicators.rsi_14} />
        <Metric label="MACD" value={indicators.macd} />
        <Metric label="MACD Signal" value={indicators.macd_signal} />
        <Metric label="MACD Hist" value={indicators.macd_hist} />
        <Metric label="EMA 20" value={indicators.ema_20} />
        <Metric label="EMA 50" value={indicators.ema_50} />
        <Metric label="SMA 20" value={indicators.sma_20} />
        <Metric label="SMA 50" value={indicators.sma_50} />
        <Metric label="SMA 200" value={indicators.sma_200} />
        <Metric label="VWAP (20d)" value={indicators.vwap} />
        <Metric label="Bollinger Upper" value={indicators.bollinger_upper} />
        <Metric label="Bollinger Lower" value={indicators.bollinger_lower} />
      </div>
      {rsiState && (
        <p className="mt-3 text-xs text-muted">
          RSI reading: <span className="font-medium text-gray-200">{rsiState}</span>
        </p>
      )}
    </div>
  );
}
