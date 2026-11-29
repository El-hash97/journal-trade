/** Journal-Trade: live CoinGecko prices for the dashboard ticker and open positions. */

export const TICKER_SYMBOLS = ["btc", "eth", "sol", "bnb", "xrp"] as const;
export const PRICE_REFRESH_MS = 60_000;

export interface LivePrice {
  /** USD price. Exchange quotes in USDT/USDC are treated as USD. */
  price: number;
  change24h: number | null;
  /** UNIX seconds of CoinGecko's last update. */
  updatedAt: number | null;
}

const QUOTES = ["FDUSD", "USDT", "USDC", "BUSD", "TUSD", "PERP", "USD"];

/** Exchange symbol to CoinGecko symbol: BTCUSDT, BTC-USDT-SWAP, BTC/USDT, BTC → "btc". */
export function baseAsset(symbol: string): string | null {
  const upper = symbol.trim().toUpperCase();
  let base = upper.split(/[-/_:]/)[0] ?? "";
  if (base === upper) {
    const quote = QUOTES.find((q) => base.endsWith(q) && base.length > q.length + 1);
    if (quote) base = base.slice(0, -quote.length);
  }
  return /^[A-Z0-9]{2,15}$/.test(base) ? base.toLowerCase() : null;
}

/** Unrealized P&L of an open position at `price` (crypto: contract multiplier 1). */
export function unrealizedPnl(
  direction: string,
  quantity: number,
  avgEntry: number,
  price: number,
): number {
  return (price - avgEntry) * quantity * (direction === "short" ? -1 : 1);
}
