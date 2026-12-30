// Shared helpers for the npm scripts.
import { spawn } from "node:child_process";
import path from "node:path";
import { root } from "./db.mjs";

const onWindows = process.platform === "win32";
export const backend = path.join(root, "backend");
export const frontend = path.join(root, "frontend");
export const python = path.join(
  backend,
  ".venv",
  onWindows ? "Scripts/python.exe" : "bin/python",
);

/** Runs a program and resolves with its exit code. `quiet` also collects its output. */
export function run(program, args, { cwd = root, env = {}, quiet = false } = {}) {
  const child = spawn(program, args, {
    cwd,
    env: { ...process.env, ...env },
    stdio: quiet ? ["ignore", "pipe", "pipe"] : "inherit",
  });
  let output = "";
  child.stdout?.on("data", (chunk) => (output += chunk));
  child.stderr?.on("data", (chunk) => (output += chunk));
  const done = new Promise((resolve, reject) => {
    child.once("error", reject);
    child.once("close", (code) => resolve({ code: code ?? 1, output }));
  });
  return { child, done };
}
