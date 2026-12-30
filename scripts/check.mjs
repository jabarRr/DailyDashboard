// Runs every check at once and prints the output of any that fail: npm run check
import { localUrl, startDb } from "./db.mjs";
import { backend, frontend, python, run } from "./run.mjs";

const stopDb = await startDb();
const checks = {
  tests: [python, ["-m", "pytest", "-q"], backend],
  "python lint": [python, ["-m", "ruff", "check", "."], backend],
  "python format": [python, ["-m", "ruff", "format", "--check", "."], backend],
  "python types": [python, ["-m", "mypy"], backend],
  "website lint": [process.execPath, ["node_modules/eslint/bin/eslint.js", "."], frontend],
  "website build": [process.execPath, ["node_modules/next/dist/bin/next", "build"], frontend],
};
const env = { TEST_DATABASE_URL: localUrl("dashboard_test") };
const results = await Promise.all(
  Object.entries(checks).map(async ([name, [program, args, cwd]]) => {
    const { code, output } = await run(program, args, { cwd, env, quiet: true }).done;
    return { name, code, output };
  }),
);
await stopDb();
for (const { code, output } of results) if (code !== 0) console.log(output);
for (const { name, code } of results) console.log(`${code === 0 ? "ok  " : "FAIL"} ${name}`);
process.exitCode = results.some(({ code }) => code !== 0) ? 1 : 0;
