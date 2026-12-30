// Regenerates the website's API types from the backend: npm run types
import { writeFileSync } from "node:fs";
import path from "node:path";
import { localUrl } from "./db.mjs";
import { backend, frontend, python, run } from "./run.mjs";

const schema = await run(python, ["-m", "app.export_schema"], {
  cwd: backend,
  env: { DATABASE_URL: localUrl("dashboard") },
  quiet: true,
}).done;
if (schema.code !== 0) throw new Error(schema.output);
const file = path.join(frontend, "openapi.json");
writeFileSync(file, schema.output);
const { code } = await run(
  process.execPath,
  ["node_modules/openapi-typescript/bin/cli.js", "openapi.json", "-o", "lib/api-types.ts"],
  { cwd: frontend },
).done;
process.exitCode = code;
