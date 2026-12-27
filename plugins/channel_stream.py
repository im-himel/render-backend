import asyncio
import os
import random
from web.utils.file_properties import get_hash
from pyrogram import Client, filters, enums
from info import BIN_CHANNEL, build_url, CHANNEL, BOT_USERNAME, IS_SHORTLINK, CHANNEL_FILE_CAPTION, HOW_TO_OPEN
from utils import get_size, get_shortlink
from Script import script
from links import is_playable
from database.users_db import db
from pyrogram.errors import FloodWait
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton

@Client.on_message(filters.channel & (filters.document | filters.video) & ~filters.forwarded, group=-1)
async def channel_receive_handler(bot: Client, broadcast: Message):
    try:
        chat_id = broadcast.chat.id
        if str(chat_id).startswith("-100"):
            is_banned = await db.is_channel_blocked(chat_id)
            if is_banned:
                block_data = await db.get_channel_block_data(chat_id)
                try:
                    await bot.send_message(
                        chat_id,
                        f"🚫 **Tʜɪꜱ ᴄʜᴀɴɴᴇʟ ɪꜱ ʙᴀɴɴᴇᴅ ғʀᴏᴍ ᴜꜱɪɴɢ ᴛʜᴇ ʙᴏᴛ.**\n\n"
                        f"🔄 **Cᴏɴᴛᴀᴄᴛ ᴀᴅᴍɪɴ ɪғ ʏᴏᴜ ᴛʜɪɴᴋ ᴛʜɪꜱ ɪꜱ ᴀ ᴍɪꜱᴛᴀᴋᴇ.**\n\n@mineheartO"
                    )
                except:
                    pass  # mute errors
                await bot.leave_chat(chat_id)
                return
        file = broadcast.document or broadcast.video
        file_name = file.file_name if file else "Unknown File"
        msg = await broadcast.forward(chat_id=BIN_CHANNEL)
        raw_stream = build_url(f"watch/{msg.id}/Dekho.mkv", {"hash": get_hash(msg)})
        raw_dl_page = build_url(f"dl/{msg.id}", {"hash": get_hash(msg)})
        raw_direct = build_url(str(msg.id), {"hash": get_hash(msg)})
        raw_file_link = f"https://t.me/{BOT_USERNAME}?start=file_{msg.id}"
        links = [("• ᴡᴀᴛᴄʜ •", raw_stream)] if is_playable(file.file_name, file.mime_type) else []
        links += [("• ᴅᴏᴡɴʟᴏᴀᴅ •", raw_dl_page), ("• ᴅɪʀᴇᴄᴛ •", raw_direct)]
        file_link = raw_file_link
        if IS_SHORTLINK:
            links = [(label, await get_shortlink(url)) for label, url in links]
            file_link = await get_shortlink(raw_file_link)
        await msg.reply_text(
            text=f"**Channel Name:** `{broadcast.chat.title}`\n**CHANNEL ID:** `{broadcast.chat.id}`\n**Rᴇǫᴜᴇsᴛ ᴜʀʟ:** {links[0][1]}",
            quote=True
        )
        new_caption = CHANNEL_FILE_CAPTION.format(CHANNEL, file_name)
        buttons_list = [
            [InlineKeyboardButton(label, url=url) for label, url in links],
            [InlineKeyboardButton('• ᴄʜᴇᴄᴋ ʜᴇʀᴇ ᴛᴏ ɢᴇᴛ ғɪʟᴇ •', url=file_link)]
        ]
        if IS_SHORTLINK:
            buttons_list.append([
                InlineKeyboardButton("• ʜᴏᴡ ᴛᴏ ᴏᴘᴇɴ •", url=HOW_TO_OPEN)
            ])
        buttons = InlineKeyboardMarkup(buttons_list)
        await bot.edit_message_caption(
            chat_id=broadcast.chat.id,
            message_id=broadcast.id,
            caption=new_caption,
            reply_markup=buttons,
            parse_mode=enums.ParseMode.HTML
        )

    except asyncio.exceptions.TimeoutError:
        print("Request Timed Out! Retrying...")
        await asyncio.sleep(5)
        await channel_receive_handler(bot, broadcast)

    except FloodWait as w:
        print(f"Sleeping for {w.value}s due to FloodWait")
        await asyncio.sleep(w.value)

    except Exception as e:
        await bot.send_message(chat_id=BIN_CHANNEL, text=f"❌ **Error:** `{e}`", disable_web_page_preview=True)
        print(f"❌ Can't edit channel message! Error: {e}")
