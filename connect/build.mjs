import { readFile, writeFile, mkdir, readdir } from "node:fs/promises";

function httpsOrigin(key) {
  const value = process.env[key];
  if (
    !value ||
    !/^https:\/\/[a-z0-9.-]+(:\d+)?$/.test(value) ||
    new URL(value).origin !== value
  ) {
    throw new Error(
      `Set ${key} to a bare HTTPS origin without a trailing slash`,
    );
  }
  return value;
}

const site = httpsOrigin("EKG_SITE_ORIGIN");
const backend = httpsOrigin("CONVEX_SITE_URL");
await mkdir("dist/public", { recursive: true });
for (const file of await readdir("public")) {
  const template = await readFile("public/" + file, "utf8");
  await writeFile(
    "dist/public/" + file,
    template.replaceAll("{{EKG_SITE_ORIGIN}}", site),
  );
}
const config = await readFile("vercel.template.json", "utf8");
await writeFile(
  "dist/vercel.json",
  config.replaceAll("{{CONVEX_SITE_URL}}", backend),
);
