import { v } from "convex/values";
import { internalMutation, type MutationCtx } from "./_generated/server";
import { startFields } from "./model";

const byFlow = (ctx: MutationCtx, flow: string) =>
  ctx.db
    .query("attempts")
    .withIndex("flow", (q) => q.eq("flow", flow))
    .unique();

export const start = internalMutation({
  args: startFields,
  handler: async (ctx, args) => {
    const now = Date.now();
    // Bound outstanding state even when clients abandon every attempt.
    if (
      (
        await ctx.db
          .query("attempts")
          .withIndex("expires", (q) => q.gt("expires", now))
          .take(500)
      ).length >= 500
    )
      return false;
    await ctx.db.insert("attempts", {
      ...args,
      failures: 0,
      expires: now + 600_000,
    });
    return true;
  },
});

export const authorize = internalMutation({
  args: {
    flow: v.string(),
    pin: v.string(),
    state: v.string(),
    browser: v.string(),
  },
  handler: async (ctx, args) => {
    const row = await byFlow(ctx, args.flow);
    if (!row || row.expires <= Date.now() || row.state || row.outcome)
      return null;
    if (row.pin !== args.pin) {
      if (row.failures >= 4) await ctx.db.delete(row._id);
      else await ctx.db.patch(row._id, { failures: row.failures + 1 });
      return null;
    }
    await ctx.db.patch(row._id, {
      state: args.state,
      browser: args.browser,
      pin: "",
    });
    return {
      provider: row.provider,
      mode: row.mode,
      challenge: row.challenge,
      installation: row.installation,
    };
  },
});

export const callback = internalMutation({
  args: {
    state: v.string(),
    browser: v.string(),
    provider: v.string(),
    outcome: v.string(),
  },
  handler: async (ctx, args) => {
    const row = await ctx.db
      .query("attempts")
      .withIndex("state", (q) => q.eq("state", args.state))
      .unique();
    if (
      !row ||
      row.expires <= Date.now() ||
      row.browser !== args.browser ||
      row.provider !== args.provider ||
      row.outcome
    )
      return false;
    await ctx.db.patch(row._id, { outcome: args.outcome, browser: undefined });
    return true;
  },
});

export const claim = internalMutation({
  args: {
    flow: v.string(),
    binding: v.string(),
    installation: v.optional(v.string()),
    challenge: v.string(),
    provider: v.string(),
    mode: v.string(),
  },
  handler: async (ctx, args) => {
    const row = await byFlow(ctx, args.flow);
    if (
      !row ||
      row.expires <= Date.now() ||
      row.binding !== args.binding ||
      row.installation !== args.installation ||
      row.challenge !== args.challenge ||
      row.provider !== args.provider ||
      row.mode !== args.mode
    )
      return null;
    if (!row.outcome) return { outcome: "", state: "" };
    // Consume before attempting exchange. Concurrent claimants cannot both succeed.
    await ctx.db.delete(row._id);
    return { outcome: row.outcome, state: row.state! };
  },
});

export const expire = internalMutation({
  args: {},
  handler: async (ctx) => {
    for (const row of await ctx.db
      .query("attempts")
      .withIndex("expires", (q) => q.lte("expires", Date.now()))
      .take(500)) {
      await ctx.db.delete(row._id);
    }
  },
});
