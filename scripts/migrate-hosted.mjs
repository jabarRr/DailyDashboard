// Updates the hosted database's tables, using the URLs in .env.hosted: npm run migrate:hosted
import path from "node:path";
import { root } from "./db.mjs";
import { backend, python, run } from "./run.mjs";

process.loadEnvFile(path.join(root, ".env.hosted"));
if (!process.env.DATABASE_URL || !process.env.DATABASE_URL_UNPOOLED) {
  throw new Error("Put DATABASE_URL and DATABASE_URL_UNPOOLED in .env.hosted first");
}
const { code } = await run(python, ["-m", "alembic", "upgrade", "head"], { cwd: backend }).done;
process.exitCode = code;
