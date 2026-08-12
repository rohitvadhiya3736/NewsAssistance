"use client";

import { useEffect, useRef } from "react";
import type { OHLCVBar } from "@/lib/types";

/**
 * Renders an OHLCV series as a candlestick chart using `lightweight-charts`
 * (TradingView's open-source charting library — the standard choice for
 * this exact use case). Loaded dynamically on the client only since it
 * touches the DOM/canvas directly and has no meaningful SSR representation.
 */
export function CandlestickChart({ bars }: { bars: OHLCVBar[] }) {
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!containerRef.current || bars.length === 0) return;

    let chart: import("lightweight-charts").IChartApi | undefined;
    let resizeObserver: ResizeObserver | undefined;

    (async () => {
      const { createChart, ColorType } = await import("lightweight-charts");
      if (!containerRef.current) return;

      chart = createChart(containerRef.current, {
        layout: {
          background: { type: ColorType.Solid, color: "transparent" },
          textColor: "#8b93a7",
        },
        grid: {
          vertLines: { color: "#1f2530" },
          horzLines: { color: "#1f2530" },
        },
        width: containerRef.current.clientWidth,
        height: 320,
        timeScale: { borderColor: "#1f2530" },
        rightPriceScale: { borderColor: "#1f2530" },
      });

      // v4 API: series types are added via dedicated `addXSeries()` methods
      // (v5 switched to `addSeries(SeriesType, ...)` — this project pins v4).
      const series = chart.addCandlestickSeries({
        upColor: "#22c55e",
        downColor: "#ef4444",
        borderVisible: false,
        wickUpColor: "#22c55e",
        wickDownColor: "#ef4444",
      });

      series.setData(
        bars.map((bar) => ({
          time: bar.trade_date,
          open: bar.open,
          high: bar.high,
          low: bar.low,
          close: bar.close,
        }))
      );
      chart.timeScale().fitContent();

      resizeObserver = new ResizeObserver((entries) => {
        const { width } = entries[0].contentRect;
        chart?.applyOptions({ width });
      });
      resizeObserver.observe(containerRef.current);
    })();

    return () => {
      resizeObserver?.disconnect();
      chart?.remove();
    };
  }, [bars]);

  if (bars.length === 0) {
    return <p className="text-sm text-muted">No historical price data available.</p>;
  }

  return <div ref={containerRef} className="w-full" />;
}
