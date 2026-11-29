"use client";

import { useEffect } from "react";
import { PRICE_REFRESH_MS, TICKER_SYMBOLS, type LivePrice } from "@/lib/live-prices";
import { useApi } from "@/lib/use-api";
import { cn, fmtNumber, pnlClass } from "@/lib/utils";

/** Polls /api/prices once a minute while the tab is visible. */
export function useLivePrices(symbols: (string | null)[]) {
  const list = [...new Set(symbols.filter((s): s is string => Boolean(s)))].sort().join(",");
  const { data, error, refresh } = useApi<{ prices: Record<string, LivePrice> }>(
    list ? `/api/prices?symbols=${list}` : null,
  );
  useEffect(() => {
    const id = setInterval(() => {
      if (!document.hidden) refresh();
    }, PRICE_REFRESH_MS);
    return () => clearInterval(id);
  }, [refresh]);
  return { prices: data?.prices ?? {}, error };
}

export const fmtPrice = (price: number) => `$${fmtNumber(price, price < 1 ? 4 : 2)}`;

export function PriceTicker({
  prices,
  error,
}: {
  prices: Record<string, LivePrice>;
  error: string | null;
}) {
  const updated = Math.max(0, ...Object.values(prices).map((p) => p.updatedAt ?? 0));
  return (
    <div className="flex flex-wrap items-center gap-2 px-4 pt-4 sm:px-6">
      {TICKER_SYMBOLS.map((symbol) => {
        const quote = prices[symbol];
        return (
          <div
            key={symbol}
            className="flex items-baseline gap-2 rounded-md border bg-card px-3 py-1.5 text-sm"
          >
            <span className="font-semibold">{symbol.toUpperCase()}</span>
            <span className="tnum">{quote ? fmtPrice(quote.price) : "–"}</span>
            {quote?.change24h != null && (
              <span className={cn("tnum text-xs", pnlClass(quote.change24h))}>
                {quote.change24h > 0 ? "+" : ""}
                {quote.change24h.toFixed(2)}%
              </span>
            )}
          </div>
        );
      })}
      <span className="text-xs text-muted-foreground">
        {error
          ? error
          : updated
            ? `CoinGecko · updated ${new Date(updated * 1000).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}`
            : "Loading prices…"}
      </span>
    </div>
  );
}
