// A real Postgres for local work and tests. Data lives in .localdb/, never in git.
import { existsSync } from "node:fs";
import { connect } from "node:net";
import path from "node:path";
import EmbeddedPostgres from "embedded-postgres";

export const root = path.resolve(import.meta.dirname, "..");
const PORT = 5433;
const databaseDir = path.join(root, ".localdb");

export const localUrl = (name) => `postgresql://postgres:local-only@127.0.0.1:${PORT}/${name}`;

function isRunning() {
  return new Promise((resolve) => {
    const socket = connect(PORT, "127.0.0.1");
    socket.once("connect", () => (socket.destroy(), resolve(true)));
    socket.once("error", () => resolve(false));
  });
}

/** Starts Postgres unless it is already up. Returns a function that stops what was started. */
export async function startDb() {
  if (await isRunning()) return async () => {};

  const pg = new EmbeddedPostgres({
    databaseDir,
    user: "postgres",
    password: "local-only",
    port: PORT,
    persistent: true,
    initdbFlags: ["--encoding=UTF8", "--locale=C"],
    postgresFlags: ["-c", "listen_addresses=127.0.0.1"],
    onLog: () => {},
  });
  if (!existsSync(path.join(databaseDir, "PG_VERSION"))) await pg.initialise();
  await pg.start();

  const client = pg.getPgClient();
  await client.connect();
  const { rows } = await client.query("SELECT datname FROM pg_database");
  await client.end();
  for (const name of ["dashboard", "dashboard_test"]) {
    if (!rows.some((row) => row.datname === name)) await pg.createDatabase(name);
  }
  return () => pg.stop();
}
