# Deploying Dekho

    Bot commands -> command primary -> else any available backup   (one active, automatic takeover via MongoDB)
    Viewers -> Vercel -> server primary -> else any available backup

Rotate any secrets that were in the original info.py.

## 1. Render
Deploy `render-backend.zip` as a Blueprint (3 command + 3 server services). Give all the same secrets
and IDs, including DATABASE_URI and DATABASE_NAME. FQDN = Vercel domain without https://,
ALLOWED_ORIGINS = https://that-domain, PROXY_SECRET matches Vercel.
Each service has INSTANCE_ROLE (command/server) and INSTANCE_ID (primary/backup-N); never repeat a pair.
Remove older services from earlier layouts first, or they will keep running the bot.

Command servers must stay awake: a sleeping standby cannot take over. Use an always-on plan.

## 2. Vercel
Set SERVER_URLS, COMMAND_SERVER_URLS, PROXY_SECRET, BOT_USERNAME, SUPPORT and CHANNEL (see `.env.example`).
Delete BACKEND_SERVER_URLS, BACKUP_SERVER_URLS and BOT_SERVER_URL. Redeploy.

## 3. Verify
/api/servers/status shows activeNode and activeCommandNode = primary.
Suspend the command primary: within about a minute activeCommandNode is one of the backups and the bot replies.
Resume it: control returns to primary. Commands sent during a switch may be missed.

## Limits to know
- **Verification links in progress are held in memory**, so users must request a new one after a command switch.
- **All video traffic now passes through Vercel** and counts against its transfer quota. Check that your
  plan and Vercel's terms suit media streaming.
- **One response can last 300 s** (up to 800 s on Pro, via `maxDuration` in `vercel.json`). Players
  re-request with Range; long downloads may be cut and need resuming.
- **A stream already playing cannot switch servers mid-response.** The next request does.
- **Failover memory is per Vercel function instance**, so different instances may notice an outage at
  slightly different moments.
- **Render free services sleep when idle** and share a monthly hour allowance. A sleeping bot server also
  stops the bot, so use a paid plan for it. Backups in the same account share account-level risk.
