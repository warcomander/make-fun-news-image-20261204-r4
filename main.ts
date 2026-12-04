// Courier for the news-image-20261204 round-4 front page.
//
// The front page is the PNG next to this file (entry.png, drawn by
// paint.py from stories.json). This script draws nothing: it confirms the
// file is a real PNG inside the 1 MiB cap, then puts a byte-identical copy
// into the directory the harness names with MAKEFUN_OUTPUT_DIR. It never
// removes the output directory itself, only the stale copy it is about to
// replace.
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync, unlinkSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const MAX_BYTES = 1024 * 1024;
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

function fail(msg: string): never {
  console.error("courier: " + msg);
  process.exit(1);
}

const root = dirname(fileURLToPath(import.meta.url));
const src = join(root, "entry.png");
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? "";
if (!outDir) fail("MAKEFUN_OUTPUT_DIR is not set");
if (!existsSync(src)) fail("entry.png is missing next to main.ts");

const data = readFileSync(src);
if (data.length < 100 || data.length > MAX_BYTES) {
  fail("entry.png is " + data.length + " bytes, outside the allowed range");
}
if (!data.subarray(0, 8).equals(PNG_MAGIC)) {
  fail("entry.png does not start with a PNG signature");
}

mkdirSync(outDir, { recursive: true });
const dst = join(outDir, "entry.png");
if (existsSync(dst)) unlinkSync(dst);
copyFileSync(src, dst);
const placed = statSync(dst).size;
if (placed !== data.length) {
  fail("copied " + placed + " of " + data.length + " bytes");
}
console.log("courier: entry.png (" + placed + " bytes) placed in " + outDir);
