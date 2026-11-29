import { expect, it } from "vitest";
import { baseAsset, unrealizedPnl } from "../src/lib/live-prices";

it("maps exchange symbols to CoinGecko symbols", () => {
  expect(baseAsset("BTCUSDT")).toBe("btc");
  expect(baseAsset("ethusdc")).toBe("eth");
  expect(baseAsset("BTC-USDT-SWAP")).toBe("btc");
  expect(baseAsset("SOL/USDT")).toBe("sol");
  expect(baseAsset("BNBFDUSD")).toBe("bnb");
  expect(baseAsset("XRP")).toBe("xrp");
  expect(baseAsset("USDCUSDT")).toBe("usdc");
  expect(baseAsset("$$")).toBeNull();
});

it("computes unrealized P&L for longs and shorts", () => {
  expect(unrealizedPnl("long", 2, 100, 110)).toBe(20);
  expect(unrealizedPnl("short", 2, 100, 110)).toBe(-20);
  expect(unrealizedPnl("short", 0.5, 100, 90)).toBe(5);
});
