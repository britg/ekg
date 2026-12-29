import { cronJobs } from "convex/server";
import { internal } from "./_generated/api";

const crons = cronJobs();
crons.interval(
  "Delete expired sign-ins",
  { minutes: 1 },
  internal.pairing.expire,
);
export default crons;
