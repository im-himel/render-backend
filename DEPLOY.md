# Deploying VYNTRA: Vercel gateway + Render backends

    Viewer -> your Vercel domain -> primary (then backup-1, backup-2) on Render

## Before you start: rotate your secrets
The original `info.py` contained a real bot token, API hash, MongoDB URI and shortener key.
Treat them as leaked: revoke the token in @BotFather, change the MongoDB password, replace
the API hash and shortener key if you can, and purge them from Git history.
These defaults are now empty, so every value must be set as an environment variable.

## 1. Render (1 primary + backups)
1. Push the contents of `render-backend.zip` to a private repo.
2. Render > New > Blueprint. `render.yaml` creates `vyntra-primary`, `vyntra-backup-1`, `vyntra-backup-2`.
   Consider less guessable service names.
3. Fill in the variables. Use identical values on all services:
   - `FQDN`: your Vercel domain only, e.g. `your-project.vercel.app` (no `https://`).
   - `ALLOWED_ORIGINS`: `https://your-project.vercel.app` (comma separated for several).
   - `PROXY_SECRET`: a long random string (also set on Vercel). Blocks direct access to Render.
     It may be left empty, on both sides.
   - `AUTH_CHANNEL`, `ADMINS` and the channel IDs: your real values.
4. Do not change `INSTANCE_ROLE` or `INSTANCE_ID`; the Blueprint sets them.
5. If you have a `HOW_TO_VERIFY` variable pointing at an onrender.com address, change it to your Vercel domain.

To add backups, copy a backup block, give it a new name and `INSTANCE_ID`, and append its URL on Vercel.

## 2. Vercel
1. Deploy the contents of `vercel-frontend.zip` (Git import, or `npx vercel --prod`). Framework preset: Other.
2. Settings > Environment Variables, following `.env.example`:
   `BACKEND_SERVER_URLS=https://primary...,https://backup-1...,https://backup-2...`
   and `PROXY_SECRET`. Never prefix these with `NEXT_PUBLIC_` or `VITE_`.
3. Redeploy after changing variables. Move your custom domain to this Vercel project and use it as `FQDN`.

## 3. Verify
    curl -s https://YOUR-DOMAIN/api/servers/status
    curl -sI https://YOUR-DOMAIN/status          # no x-render-* headers
    npm run build && grep -rniE "onrender|BACKEND_SERVER" public/    # must print nothing
    npm test                                      # failover and leak tests, local only
In browser DevTools > Network, every request to the app should use your domain
(player scripts and fonts still load from their public CDNs).

To test failover, suspend the primary in Render, request the status again (`activeNode` should be
`backup-1`) and open a file link. Resume it; traffic returns within about 30 seconds.

## Limits to know
- **Bot commands run on the primary only.** Backups keep existing links, pages, streams and downloads
  working, but the bot will not reply while the primary is down. For a long outage, set a backup to
  `INSTANCE_ROLE=primary` and redeploy it; set it back before the old primary returns.
- **All video traffic now passes through Vercel** and counts against its transfer quota. Check that your
  plan and Vercel's terms suit media streaming.
- **One response can last 300 s** (up to 800 s on Pro, via `maxDuration` in `vercel.json`). Players
  re-request with Range; long downloads may be cut and need resuming.
- **A stream already playing cannot switch servers mid-response.** The next request does.
- **Failover memory is per Vercel function instance**, so different instances may notice an outage at
  slightly different moments.
- **Render free services sleep when idle** and share a monthly hour allowance. A sleeping primary also
  stops the bot, so use a paid plan for it. Backups in the same account share account-level risk.
