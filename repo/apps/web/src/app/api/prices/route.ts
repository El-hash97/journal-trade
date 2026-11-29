import { bad, handler, ok, requireValue } from "@/server/api";
import { fetchPrices, PriceError } from "@/server/coingecko";

/** Live USD prices from CoinGecko, e.g. /api/prices?symbols=btc,eth. The API key stays server-side. */
export const GET = handler(async (request: Request) => {
  const symbols = (new URL(request.url).searchParams.get("symbols") ?? "")
    .split(",")
    .map((s) => s.trim().toLowerCase())
    .filter(Boolean);
  requireValue(
    symbols.length > 0 && symbols.length <= 30 && symbols.every((s) => /^[a-z0-9]{2,15}$/.test(s)),
    "Pass 1-30 coin symbols, e.g. symbols=btc,eth.",
  );
  try {
    return ok({ prices: await fetchPrices(symbols), source: "CoinGecko" });
  } catch (error) {
    if (error instanceof PriceError) return bad(error.message, 503);
    throw error;
  }
});
