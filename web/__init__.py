from aiohttp import web
from .stream_routes import routes
from asyncio import sleep
from datetime import datetime, timedelta
from database.users_db import db
from info import PREMIUM_LOGS, ALLOWED_ORIGINS, PROXY_SECRET, URL
import hmac
import re
from pyrogram import Client

LOCAL_ORIGIN = re.compile(r"https?://(localhost|127\.0\.0\.1)(:\d+)?")

async def add_cors_headers(request, response):
    # A signal (not a middleware) so it also applies to streamed responses.
    origin = request.headers.get("Origin", "")
    if origin and (origin in ALLOWED_ORIGINS or origin == URL.rstrip("/") or LOCAL_ORIGIN.fullmatch(origin)):
        response.headers["Access-Control-Allow-Origin"] = origin
        response.headers["Access-Control-Allow-Methods"] = "GET, HEAD, OPTIONS"
        response.headers["Access-Control-Allow-Headers"] = "Range, Content-Type, Accept"
        response.headers["Access-Control-Expose-Headers"] = "Content-Length, Content-Range, Accept-Ranges"
        response.headers["Vary"] = "Origin"

@web.middleware
async def gateway_middleware(request, handler):
    if request.method == "OPTIONS":
        return web.Response(status=204)
    if PROXY_SECRET and request.path != "/health":
        sent = request.headers.get("X-Proxy-Secret", "")
        if not hmac.compare_digest(sent.encode(), PROXY_SECRET.encode()):
            return web.Response(status=403, text="Forbidden")
    return await handler(request)

async def web_server():
    web_app = web.Application(client_max_size=30000000, middlewares=[gateway_middleware])
    web_app.on_response_prepare.append(add_cors_headers)
    web_app.add_routes(routes)
    return web_app

REMINDER_TIMES = [
    ("1d", timedelta(days=1)),
    ("5h30m", timedelta(hours=5, minutes=30)),
    ("50m", timedelta(minutes=50))
]

async def check_expired_premium(client):
    while True:
        now = datetime.utcnow()
        expired_users = await db.get_expired(now)
        for user in expired_users:
            user_id = user["id"]
            await db.remove_premium_access(user_id)
            unset_flags = {f"reminder_{label}_sent": "" for label, _ in REMINDER_TIMES}
            await db.users.update_one({"id": user_id}, {"$unset": unset_flags})
            try:
                tg_user = await client.get_users(user_id)
                await client.send_message(
                    user_id,
                    f"<b>ʜᴇʏ {tg_user.mention},\n\nʏᴏᴜʀ ᴘʀᴇᴍɪᴜᴍ ᴀᴄᴄᴇss ʜᴀs ᴇxᴘɪʀᴇᴅ.\n\nTᴀᴘ /plan ꜰᴏʀ ʀᴇɴᴇᴡᴀʟ ᴏᴘᴛɪᴏɴs.</b>"
                )
                await client.send_message(
                    PREMIUM_LOGS,
                    f"<b>#Premium_Expired\nUser: {tg_user.mention}\nID: <code>{user_id}</code></b>"
                )
            except Exception as e:
                print(f"[EXPIRED ERROR] {e}")
            await sleep(0.5)
        for label, delta in REMINDER_TIMES:
            reminder_users = await db.get_expiring_soon(label, delta)
            for user in reminder_users:
                user_id = user["id"]
                try:
                    tg_user = await client.get_users(user_id)
                    await client.send_message(
                        user_id,
                        f"<b>ʜᴇʏ {tg_user.mention},\n\nʏᴏᴜʀ ᴘʀᴇᴍɪᴜᴍ ᴡɪʟʟ ᴇxᴘɪʀᴇ ɪɴ {label}.\nTᴀᴘ /plan ᴛᴏ ʀᴇɴᴇᴡ ɴᴏᴡ!</b>"
                    )
                    await client.send_message(
                        PREMIUM_LOGS,
                        f"<b>#Reminder ({label})\nUser: {tg_user.mention}\nID: <code>{user_id}</code></b>"
                    )
                except Exception as e:
                    print(f"[REMINDER ERROR] {e}")
                await sleep(0.5)
        await sleep(1)
