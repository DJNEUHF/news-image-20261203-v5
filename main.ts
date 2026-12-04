// main.ts — news-image-20261203-v5 entry point (Node 22, stdlib only).
//
// Runs draw.py to render entry.png into MAKEFUN_OUTPUT_DIR (or this
// script's directory when the variable is unset). draw.py gets a hard
// 10-second budget: on timeout, error, or non-zero exit the bundled
// entry.png shipped next to this file is copied to the output directory
// instead, so the run still produces a valid image.
//
// Gate checks (PNG signature, 1024x1024, <= 1 MiB) only print warnings;
// the run only fails (exit 1) when no entry.png exists at the end.

import { spawn } from "node:child_process";
import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const DRAW_TIMEOUT_MS = 10_000;
const EXPECTED_WIDTH = 1024;
const EXPECTED_HEIGHT = 1024;
const MAX_BYTES = 1024 * 1024;

const SCRIPT_DIR = dirname(fileURLToPath(import.meta.url));
const OUT_DIR = process.env.MAKEFUN_OUTPUT_DIR || SCRIPT_DIR;
const OUT_PATH = join(OUT_DIR, "entry.png");
const BUNDLED_PATH = join(SCRIPT_DIR, "entry.png");

function warn(message: string): void {
  console.log(`[main.ts] warning: ${message}`);
}

// Gate checks: PNG signature, dimensions from the IHDR chunk, file size.
// Warnings only — never exits.
function gateCheck(path: string): void {
  let buf: Buffer;
  try {
    buf = readFileSync(path);
  } catch {
    warn(`cannot read ${path} for gate checks`);
    return;
  }
  const pngSig = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (!buf.subarray(0, 8).equals(pngSig)) {
    warn(`${path} is not a PNG file`);
    return;
  }
  if (buf.length >= 24) {
    const width = buf.readUInt32BE(16);
    const height = buf.readUInt32BE(20);
    if (width !== EXPECTED_WIDTH || height !== EXPECTED_HEIGHT) {
      warn(`unexpected size ${width}x${height}, expected 1024x1024`);
    }
  } else {
    warn(`${path} is too short to read PNG dimensions`);
  }
  if (buf.length > MAX_BYTES) {
    warn(`size ${buf.length} bytes exceeds 1 MiB`);
  }
}

// Runs `python3 draw.py` with the output directory passed through the
// environment. Resolves true only when the child exits 0 within the
// timeout; anything else (timeout, spawn error, non-zero exit) is a
// draw failure and the caller falls back to the bundled image.
function runDraw(): Promise<boolean> {
  return new Promise((resolve) => {
    const child = spawn("python3", ["draw.py"], {
      cwd: SCRIPT_DIR,
      env: { ...process.env, MAKEFUN_OUTPUT_DIR: OUT_DIR },
      stdio: "inherit",
    });
    let settled = false;
    const timer = setTimeout(() => {
      if (settled) return;
      settled = true;
      console.log(
        `[main.ts] draw.py exceeded ${DRAW_TIMEOUT_MS} ms, killing it`,
      );
      child.kill("SIGKILL");
      resolve(false);
    }, DRAW_TIMEOUT_MS);
    child.on("error", (err) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      console.log(`[main.ts] failed to spawn draw.py: ${err.message}`);
      resolve(false);
    });
    child.on("close", (code) => {
      if (settled) return;
      settled = true;
      clearTimeout(timer);
      if (code === 0) {
        resolve(true);
      } else {
        console.log(`[main.ts] draw.py exited with code ${code}`);
        resolve(false);
      }
    });
  });
}

function fallbackCopy(): boolean {
  try {
    copyFileSync(BUNDLED_PATH, OUT_PATH);
    console.log(`[main.ts] fallback: copied bundled entry.png to ${OUT_PATH}`);
    return true;
  } catch (err) {
    console.log(
      `[main.ts] fallback copy failed: ${err instanceof Error ? err.message : err}`,
    );
    return false;
  }
}

async function main(): Promise<void> {
  const started = Date.now();
  try {
    mkdirSync(OUT_DIR, { recursive: true });
  } catch (err) {
    warn(
      `cannot create output dir ${OUT_DIR}: ${err instanceof Error ? err.message : err}`,
    );
  }
  const drew = await runDraw();
  if (!drew) {
    fallbackCopy();
  }
  if (!existsSync(OUT_PATH)) {
    console.log(`[main.ts] error: no entry.png at ${OUT_PATH}`);
    process.exit(1);
  }
  gateCheck(OUT_PATH);
  const size = statSync(OUT_PATH).size;
  console.log(
    `[main.ts] done: ${OUT_PATH} (${size} bytes, drew=${drew}) in ${Date.now() - started} ms`,
  );
}

main();
