// Runs the backend tests against the local database: npm test
import { localUrl, startDb } from "./db.mjs";
import { backend, python, run } from "./run.mjs";

const stopDb = await startDb();
const { done } = run(python, ["-m", "pytest", ...process.argv.slice(2)], {
  cwd: backend,
  env: { TEST_DATABASE_URL: localUrl("dashboard_test") },
});
process.exitCode = (await done).code;
await stopDb();
