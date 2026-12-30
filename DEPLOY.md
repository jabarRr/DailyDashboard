# Deploying

Needs free Neon and Vercel accounts. Never paste any of these values into chat, an issue or a commit.

1. **Neon:** create a project in the London region. Copy the pooled and direct connection strings into a new file, `.env.hosted`, as `DATABASE_URL` and `DATABASE_URL_UNPOOLED`.
2. **Tables:** run `npm run migrate:hosted`. Do this again whenever a new migration is added, before deploying.
3. **Passphrase:** run `npm run passphrase`. It saves a hash in `.env`.
4. **Vercel:** import the GitHub repo and keep the root folder as it is. Add three environment variables:
   - `DATABASE_URL`: the pooled string
   - `APP_PASSPHRASE_HASH`: the value from `.env`, without the quotes around it
   - `FEED_KEY`: the value from `.env`, which `npm run dev` creates. It encrypts your timetable link, so if it changes you'll need to paste the link again
5. **Region:** in the project's function settings, choose London, so the API sits near the database.
6. **Deploy,** then open the site's address with `/api/health` on the end. It should say `"ok"`.

Vercel redeploys whenever `main` is pushed.
