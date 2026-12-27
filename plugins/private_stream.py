import asyncio
import time
from pyrogram import Client, filters
from pyrogram.types import Message, InlineKeyboardMarkup, InlineKeyboardButton
from pyrogram.errors import FloodWait
from info import build_url, BOT_USERNAME, BIN_CHANNEL, CHANNEL, PROTECT_CONTENT, FSUB, MAX_FILES
from database.users_db import db
from web.utils.file_properties import get_hash
from utils import get_size
from plugins.avbot import av_verification, is_user_allowed, is_user_joined
from Script import script
from links import is_playable

@Client.on_message(filters.private & (filters.document | filters.video | filters.audio), group=4)
async def private_receive_handler(c: Client, m: Message):                    
    user_id = m.from_user.id

    # ✅ Force subscription check
    if FSUB and not await is_user_joined(c, m): 
        return

    # 🔒 User Ban Check
    is_banned = await db.is_user_blocked(user_id)
    if is_banned:
        user_data = await db.get_block_data(user_id)
        await m.reply(
            f"🚫 **Yᴏᴜ ᴀʀᴇ ʙᴀɴɴᴇᴅ ғʀᴏᴍ ᴜꜱɪɴɢ ᴛʜɪꜱ ʙᴏᴛ.**\n\n"
            f"🔄 **Cᴏɴᴛᴀᴄᴛ ᴀᴅᴍɪɴ ɪғ ʏᴏᴜ ᴛʜɪɴᴋ ᴛʜɪꜱ ɪꜱ ᴀ ᴍɪꜱᴛᴀᴋᴇ.**\n\n@mineheartO"
        )
        return
    if not await db.has_premium_access(user_id):
        is_allowed, remaining_time = await is_user_allowed(user_id)
        if not is_allowed:
            await m.reply_text(
                f"🚫 **Yᴏᴜ ʜᴀᴠᴇ ᴀʟʀᴇᴀᴅʏ ꜱᴇɴᴛ {MAX_FILES} ғɪʟᴇꜱ!**\nPʟᴇᴀꜱᴇ **{remaining_time} Sᴇᴄᴏɴᴅꜱ** ᴛʀʏ ᴀɢᴀɪɴ ʟᴀᴛᴇʀ।",
                quote=True
            )
            return

    file_id = m.document or m.video or m.audio
    file_name = file_id.file_name if file_id.file_name else f"Dekho_{int(time.time())}.mkv"
    file_size = get_size(file_id.file_size)

    if not await db.has_premium_access(user_id):
        verified = await av_verification(c, m)
        if not verified:
            return

    try:
        forwarded = await m.forward(chat_id=BIN_CHANNEL)
        hash_str = get_hash(forwarded)
        stream = build_url(f"watch/{forwarded.id}/Dekho_{int(time.time())}.mkv", {"hash": hash_str})
        dl_page = build_url(f"dl/{forwarded.id}", {"hash": hash_str})
        direct = build_url(str(forwarded.id), {"hash": hash_str})
        playable = is_playable(file_id.file_name or (file_name if m.video else ""), file_id.mime_type)

        links = [("🖥 Watch", "• ᴡᴀᴛᴄʜ •", stream)] if playable else []
        links += [("📥 Download", "• ᴅᴏᴡɴʟᴏᴀᴅ •", dl_page), ("⚡ Direct", "• ᴅɪʀᴇᴄᴛ •", direct)]
        link_text = "\n\n".join(f"<b>{title} : </b> <code>{url}</code>" for title, _, url in links)
        link_buttons = [InlineKeyboardButton(label, url=url) for _, label, url in links]
        file_link = f"https://t.me/{BOT_USERNAME}?start=file_{forwarded.id}"
        share_link = f"https://t.me/share/url?url={file_link}"

        # ✅ Save file in MongoDB
        await db.files.insert_one({
            "user_id": user_id,
            "file_name": file_name,
            "file_size": file_size,
            "file_id": forwarded.id,
            "hash": hash_str,
            "timestamp": time.time()
        })

        await forwarded.reply_text(
            f"Requested By: [{m.from_user.first_name}](tg://user?id={user_id})\nUser ID: {user_id}\nLink: {links[0][2]}",
            disable_web_page_preview=True,
            quote=True
        )

        await m.reply_text(
            script.CAPTION_TXT.format(CHANNEL, file_name, file_size, link_text),
            disable_web_page_preview=True,
            reply_markup=InlineKeyboardMarkup([
                link_buttons,
                [InlineKeyboardButton("• ɢᴇᴛ ғɪʟᴇ •", url=file_link),
                 InlineKeyboardButton("• ꜱʜᴀʀᴇ•", url=share_link)],
                [InlineKeyboardButton("• ᴅᴇʟᴇᴛᴇ ғɪʟᴇ •", callback_data=f"deletefile_{forwarded.id}"),
                 InlineKeyboardButton("• ᴄʟᴏꜱᴇ •", callback_data="close_data")]
            ])
        )

    except FloodWait as e:
        await asyncio.sleep(e.value)
        await c.send_message(BIN_CHANNEL, f"⚠️ FloodWait: {e.value}s from {m.from_user.first_name}")
