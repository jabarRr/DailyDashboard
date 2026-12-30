// Sets the sign-in passphrase: npm run passphrase
import { localUrl } from "./db.mjs";
import { backend, python, run } from "./run.mjs";

const { code } = await run(python, ["-m", "app.set_passphrase"], {
  cwd: backend,
  env: { DATABASE_URL: localUrl("dashboard") },
}).done;
process.exitCode = code;
