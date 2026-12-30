import { v } from "convex/values";

export const startFields = {
  flow: v.string(),
  binding: v.string(),
  installation: v.optional(v.string()),
  challenge: v.string(),
  pin: v.string(),
  provider: v.string(),
  mode: v.union(v.literal("read"), v.literal("publish")),
};
