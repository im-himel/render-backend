import os, sys, glob, pytz, asyncio, logging, importlib
from pathlib import Path
from pyrogram import idle

#Dont Remove My Credit @AV_BOTz_UPDATE 
#This Repo Is By @BOT_OWNER26 
# For Any Kind Of Error Ask Us In Support Group @AV_SUPPORT_GROUP

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logging.getLogger("aiohttp").setLevel(logging.ERROR)
logging.getLogger("pyrogram").setLevel(logging.ERROR)
logging.getLogger("aiohttp.web").setLevel(logging.ERROR)
 
from info import *
from motor.motor_asyncio import AsyncIOMotorClient
from leader import wait_for_leadership, hold_leadership
_missing = [n for n, v in (("API_ID", API_ID), ("API_HASH", API_HASH), ("BOT_TOKEN", BOT_TOKEN), ("DATABASE_URI", DB_URL)) if not v]
if _missing:
    sys.exit("Missing required environment variables: " + ", ".join(_missing))
from typing import Union, Optional, AsyncGenerator
from Script import script 
from datetime import date, datetime 
from aiohttp import web
from web import web_server, check_expired_premium
from web.server import Webavbot
from utils import temp, ping_server
from web.server.clients import initialize_clients

#Dont Remove My Credit @AV_BOTz_UPDATE 
#This Repo Is By @BOT_OWNER26 
# For Any Kind Of Error Ask Us In Support Group @AV_SUPPORT_GROUP

ppath = "plugins/*.py"
files = glob.glob(ppath)
loop = asyncio.get_event_loop()

async def wait_as_standby():
    # Listen on the port while waiting, so Render and the status check see this node.
    async def health(_):
        return web.json_response({"status": "ok", "role": INSTANCE_ROLE, "id": INSTANCE_ID, "active": False})
    app = web.Application()
    app.router.add_get("/health", health)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "0.0.0.0", PORT).start()
    col = AsyncIOMotorClient(DB_URL)[DB_NAME]["cluster"]
    await wait_for_leadership(col, INSTANCE_ID)
    await runner.cleanup()

    def lost():
        logging.warning("No longer the active command server; restarting")
        os._exit(1)  # Render restarts the service, which returns to standby

    asyncio.get_running_loop().create_task(hold_leadership(col, INSTANCE_ID, lost))


async def start():
    if IS_PRIMARY:
        await wait_as_standby()
    await Webavbot.start()  # only after this node is allowed to connect
    print('\n')
    print('Initalizing Your Bot')
    bot_info = await Webavbot.get_me()
    await initialize_clients()
    for name in files:
        with open(name) as a:
            patt = Path(a.name)
            plugin_name = patt.stem.replace(".py", "")
            plugins_dir = Path(f"plugins/{plugin_name}.py")
            import_path = "plugins.{}".format(plugin_name)
            spec = importlib.util.spec_from_file_location(import_path, plugins_dir)
            load = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(load)
            sys.modules["plugins." + plugin_name] = load
            print("Imported => " + plugin_name)

#Dont Remove My Credit @AV_BOTz_UPDATE 
#This Repo Is By @BOT_OWNER26 
# For Any Kind Of Error Ask Us In Support Group @AV_SUPPORT_GROUP
    
    if ON_HEROKU and IS_PRIMARY:
        asyncio.create_task(ping_server())
    me = await Webavbot.get_me()
    temp.BOT = Webavbot
    temp.ME = me.id
    temp.U_NAME = me.username
    temp.B_NAME = me.first_name
    tz = pytz.timezone('Asia/Dhaka')
    today = date.today()
    now = datetime.now(tz)
    time = now.strftime("%H:%M:%S %p")
    if IS_PRIMARY:
        Webavbot.loop.create_task(check_expired_premium(Webavbot))
        await Webavbot.send_message(chat_id=LOG_CHANNEL, text=script.RESTART_TXT.format(today, time))
        await Webavbot.send_message(chat_id=ADMINS[0] ,text='<b>ʙᴏᴛ ʀᴇsᴛᴀʀᴛᴇᴅ !!</b>')
        await Webavbot.send_message(chat_id=SUPPORT_GROUP, text=f"<b>{me.mention} ʀᴇsᴛᴀʀᴛᴇᴅ 🤖</b>")
    app = web.AppRunner(await web_server())
    await app.setup()
    bind_address = "0.0.0.0"
    await web.TCPSite(app, bind_address, PORT).start()
    await idle()

#Dont Remove My Credit @AV_BOTz_UPDATE 
#This Repo Is By @BOT_OWNER26 
# For Any Kind Of Error Ask Us In Support Group @AV_SUPPORT_GROUP

if __name__ == '__main__':
    try:
        loop.run_until_complete(start())
    except KeyboardInterrupt:
        logging.info('----------------------- Service Stopped -----------------------')


