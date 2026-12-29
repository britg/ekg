import { defineSchema, defineTable } from "convex/server";
import { v } from "convex/values";
import { startFields } from "./model";

export default defineSchema({
  attempts: defineTable({
    ...startFields,
    expires: v.number(),
    failures: v.number(),
    state: v.optional(v.string()),
    browser: v.optional(v.string()),
    outcome: v.optional(v.string()),
  })
    .index("flow", ["flow"])
    .index("state", ["state"])
    .index("expires", ["expires"]),
});
