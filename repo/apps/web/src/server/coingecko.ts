import { PRICE_REFRESH_MS, type LivePrice } from "@/lib/live-prices";

// Demo keys use api.coingecko.com; Pro keys use pro-api.coingecko.com + x-cg-pro-api-key.
// ponytail: Demo only, add a COINGECKO_PLAN switch if the key is ever upgraded to Pro.
const BASE = "https://api.coingecko.com/api/v3";

/** Shared across browser tabs so polling never exceeds one upstream call per minute. */
const cache = new Map<string, { at: number; prices: Record<string, LivePrice> }>();

export class PriceError extends Error {}

export async function fetchPrices(symbols: string[]): Promise<Record<string, LivePrice>> {
  const key = process.env.COINGECKO_API_KEY?.trim();
  if (!key)
    throw new PriceError(
      "Set COINGECKO_API_KEY (apps/web/.env.local locally, or the host's environment variables) and restart.",
    );
  const list = [...new Set(symbols)].sort().join(",");
  const hit = cache.get(list);
  if (hit && Date.now() - hit.at < PRICE_REFRESH_MS) return hit.prices;

  const query = new URLSearchParams({
    symbols: list,
    vs_currencies: "usd",
    include_24hr_change: "true",
    include_last_updated_at: "true",
  });
  let body: Record<string, Record<string, number>>;
  try {
    const response = await fetch(`${BASE}/simple/price?${query}`, {
      headers: { "x-cg-demo-api-key": key, accept: "application/json" },
      cache: "no-store",
      signal: AbortSignal.timeout(10_000),
    });
    if (!response.ok) throw new PriceError(`CoinGecko responded ${response.status}.`);
    body = await response.json();
  } catch (error) {
    // Keep showing the last known prices through brief outages or rate limits.
    if (hit) return hit.prices;
    throw error instanceof PriceError ? error : new PriceError("CoinGecko is unreachable.");
  }

  const prices: Record<string, LivePrice> = {};
  for (const [symbol, row] of Object.entries(body)) {
    if (typeof row?.usd !== "number") continue;
    prices[symbol] = {
      price: row.usd,
      change24h: typeof row.usd_24h_change === "number" ? row.usd_24h_change : null,
      updatedAt: typeof row.last_updated_at === "number" ? row.last_updated_at : null,
    };
  }
  if (cache.size > 50) cache.clear();
  cache.set(list, { at: Date.now(), prices });
  return prices;
}
