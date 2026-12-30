// Starts the database, API and website together: npm run dev
import { spawnSync } from "node:child_process";
import { localUrl, startDb } from "./db.mjs";
import { backend, frontend, python, run } from "./run.mjs";

const url = localUrl("dashboard");
const env = { DATABASE_URL: url, DATABASE_URL_UNPOOLED: url, SECURE_COOKIES: "false" };

await run(python, ["-m", "app.ensure_feed_key"], { cwd: backend, env }).done;
console.log("Starting the database...");
const stopDb = await startDb();
const migration = await run(python, ["-m", "alembic", "upgrade", "head"], { cwd: backend, env })
  .done;
if (migration.code !== 0) {
  await stopDb();
  process.exit(1);
}

const apps = [
  run(python, ["-m", "uvicorn", "app.main:app", "--port", "8000", "--reload"], {
    cwd: backend,
    env,
  }),
  run(process.execPath, ["node_modules/next/dist/bin/next", "dev"], { cwd: frontend }),
];

/** On Windows, killing a program leaves the ones it started running, so end the whole tree. */
function kill(child) {
  if (child.exitCode !== null) return;
  if (process.platform === "win32") spawnSync("taskkill", ["/pid", child.pid, "/t", "/f"]);
  else child.kill();
}

let stopping = false;
async function stop() {
  if (stopping) return;
  stopping = true;
  for (const { child } of apps) kill(child);
  await Promise.all(apps.map(({ done }) => done));
  // Ctrl+C may already have stopped the database, so don't wait for it forever.
  await Promise.race([stopDb(), new Promise((resolve) => setTimeout(resolve, 5000))]);
  process.exit(0);
}
process.on("SIGINT", stop);
process.on("SIGTERM", stop);
// If one stops on its own, stop the other too.
await Promise.race(apps.map(({ done }) => done));
await stop();
