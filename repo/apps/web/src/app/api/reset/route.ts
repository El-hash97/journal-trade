import { eq } from "drizzle-orm";
import {
  accounts,
  attachments,
  db,
  executions,
  folders,
  importBatches,
  importSourceAliases,
  importSources,
  journalDays,
  missedTrades,
  noteTemplates,
  notes,
  playbooks,
  progressChecks,
  progressRules,
  propAccounts,
  propAudit,
  propEntries,
  propReceipts,
  settings,
  tradeExcursions,
  tradeRuleChecks,
  trades,
} from "@/db";
import { handler, ok, requireValue } from "@/server/api";

/**
 * Journal-Trade: wipe every journal record (accounts, trades, notes, playbooks,
 * progress, missed trades, attachments) to start fresh. Settings, saved API keys,
 * market-data connections and uploaded candle CSVs are kept.
 */
export const POST = handler(async (request: Request) => {
  const body = await request.json();
  requireValue(body?.confirm === "RESET", "Type RESET to confirm.");
  db.transaction((tx) => {
    // Children before parents so foreign keys stay satisfied.
    for (const table of [
      tradeExcursions,
      tradeRuleChecks,
      trades,
      executions,
      importBatches,
      importSourceAliases,
      importSources,
      propReceipts,
      propEntries,
      propAudit,
      propAccounts,
      accounts,
      journalDays,
      notes,
      attachments,
      noteTemplates,
      playbooks,
      progressChecks,
      progressRules,
      missedTrades,
    ])
      tx.delete(table).run();
    tx.delete(folders).where(eq(folders.kind, "user")).run();
    // Journal defaults point at account ids that no longer exist.
    tx.delete(settings).where(eq(settings.key, "journalDefaults")).run();
  });
  return ok({ reset: true });
});
