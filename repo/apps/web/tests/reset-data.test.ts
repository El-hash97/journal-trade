import { afterAll, expect, it, vi } from "vitest";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

const previous = process.env.JOURNAL_DATA_DIR;
const scratch = mkdtempSync(join(tmpdir(), "journal-reset-"));
process.env.JOURNAL_DATA_DIR = scratch;
vi.stubEnv("JOURNAL_PASSWORD", "");
vi.mock("next/headers", () => ({ cookies: async () => ({ get: () => undefined }) }));
const { db, accounts, executions, trades, folders, notes, playbooks, settings } =
  await import("../src/db");
const { loadDemoData } = await import("../src/server/demo");
const { POST } = await import("../src/app/api/reset/route");

const reset = (body: unknown) =>
  POST(new Request("http://localhost/api/reset", { method: "POST", body: JSON.stringify(body) }));

afterAll(() => {
  db.$client.close();
  vi.unstubAllEnvs();
  if (previous === undefined) delete process.env.JOURNAL_DATA_DIR;
  else process.env.JOURNAL_DATA_DIR = previous;
  rmSync(scratch, { recursive: true, force: true });
});

it("wipes journal records but keeps settings and system folders", async () => {
  loadDemoData();
  db.insert(folders).values({ id: "f1", name: "Mine", kind: "user", createdAt: "2026-01-01" }).run();
  db.insert(notes)
    .values({ id: "n1", folderId: "f1", createdAt: "2026-01-01", updatedAt: "2026-01-01" })
    .run();
  db.insert(playbooks).values({ id: "p1", name: "Breakout", createdAt: "2026-01-01" }).run();
  db.insert(settings).values({ key: "timeZone", value: "Asia/Jakarta" }).run();
  db.insert(settings).values({ key: "journalDefaults", value: "{}" }).run();
  expect(db.select().from(trades).all().length).toBeGreaterThan(0);

  expect((await reset({})).status).toBe(400);
  expect(db.select().from(accounts).all()).toHaveLength(1);

  expect((await reset({ confirm: "RESET" })).status).toBe(200);
  for (const table of [accounts, executions, trades, notes, playbooks])
    expect(db.select().from(table).all()).toHaveLength(0);
  expect(db.select().from(folders).all().every((f) => f.kind === "system")).toBe(true);
  expect(db.select().from(folders).all().length).toBeGreaterThan(0);
  expect(db.select().from(settings).all().map((s) => s.key)).toEqual(["timeZone"]);
});
