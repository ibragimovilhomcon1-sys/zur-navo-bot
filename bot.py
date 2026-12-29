import os
import html
import logging
import requests
import telebot
from telebot import types
from dotenv import load_dotenv

logging.disable(logging.CRITICAL)
load_dotenv()

TOKEN = os.getenv("BOT_TOKEN")
YOUTUBE_API_KEY = os.getenv("YOUTUBE_API_KEY")
ADMIN_URL = os.getenv("ADMIN_URL", "https://t.me/IlhomjXX")

if not TOKEN:
    raise SystemExit("BOT_TOKEN topilmadi! .env faylini tekshiring.")

bot = telebot.TeleBot(TOKEN)
user_modes = {}

def main_menu():
    kb = types.InlineKeyboardMarkup(row_width=2)
    kb.add(
        types.InlineKeyboardButton("🎵 МУСИҚА", callback_data="music"),
        types.InlineKeyboardButton("🎬 КИНО", callback_data="movie")
    )
    kb.add(
        types.InlineKeyboardButton("🔍 ҚИДИРИШ", callback_data="search"),
        types.InlineKeyboardButton("👤 ПРОФИЛЬ", callback_data="profile")
    )
    kb.add(
        types.InlineKeyboardButton("⚡ ТЕЗКОР ЮКЛАШ", callback_data="fast")
    )
    kb.add(
        types.InlineKeyboardButton("ℹ️ БОТ ҲАҚИДА", callback_data="about")
    )
    return kb

@bot.message_handler(commands=["start"])
def start(message):
    user_modes.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        "💜 <b>ZUR NAVO BOT</b>\n"
        "━━━━━━━━━━━━━━━━━━\n"
        "🎧 Мусиқа ва кино оламига хуш келибсиз!\n\n"
        "✨ Керакли бўлимни танланг:",
        parse_mode="HTML",
        reply_markup=main_menu()
    )

@bot.callback_query_handler(func=lambda call: True)
def buttons(call):
    cid = call.message.chat.id
    uid = call.from_user.id
    data = call.data
    bot.answer_callback_query(call.id)

    if data in ("music", "movie", "search"):
        user_modes[uid] = data

        if data == "music":
            prompt = "🎵 Қидирмоқчи бўлган қўшиқ ёки хонанда номини ёзинг:"
        elif data == "movie":
            prompt = "🎬 Қидирмоқчи бўлган кино номини ёзинг:"
        else:
            prompt = "🔍 Қидирмоқчи бўлган қўшиқ ёки видео номини ёзинг:"

        bot.send_message(cid, prompt)
        return

    user_modes.pop(uid, None)

    if data == "profile":
        user = call.from_user
        username = f"@{user.username}" if user.username else "Мавжуд эмас"
        text = (
            "👤 <b>СИЗНИНГ ПРОФИЛИНГИЗ</b>\n"
            "━━━━━━━━━━━━━━━━━━\n"
            f"📝 Исм: {html.escape(user.first_name or '')}\n"
            f"🆔 ID: <code>{user.id}</code>\n"
            f"🌐 Username: {html.escape(username)}"
        )

    elif data == "fast":
        kb = types.InlineKeyboardMarkup()
        kb.add(types.InlineKeyboardButton(
            "👨‍💻 АДМИН БИЛАН БОҒЛАНИШ", url=ADMIN_URL
        ))
        kb.add(types.InlineKeyboardButton(
            "🏠 АСОСИЙ МЕНЮ", callback_data="home"
        ))
        bot.send_message(
            cid,
            "⚡ <b>ТЕЗКОР ЮКЛАШ</b>\n\n"
            "Тезкор ёрдам учун администратор билан боғланинг.",
            parse_mode="HTML",
            reply_markup=kb
        )
        return

    elif data == "about":
        text = (
            "💜 <b>ZUR NAVO BOT</b>\n\n"
            "🎵 Мусиқа қидириш\n"
            "🎬 Кино қидириш\n"
            "🔍 YouTube қидируви\n"
            "⚡ Админ билан боғланиш"
        )

    elif data == "home":
        text = "💜 <b>ZUR NAVO BOT</b>\n\nКеракли бўлимни танланг:"
    else:
        return

    try:
        bot.edit_message_text(
            text, cid, call.message.message_id,
            parse_mode="HTML", reply_markup=main_menu()
        )
    except Exception:
        bot.send_message(
            cid, text, parse_mode="HTML", reply_markup=main_menu()
        )

def youtube_search(query):
    if not YOUTUBE_API_KEY:
        return None

    url = "https://www.googleapis.com/youtube/v3/search"
    params = {
        "part": "snippet",
        "q": query,
        "type": "video",
        "maxResults": 5,
        "key": YOUTUBE_API_KEY
    }

    response = requests.get(url, params=params, timeout=20)
    response.raise_for_status()
    return response.json().get("items", [])

@bot.message_handler(content_types=["text"])
def other_messages(message):
    if message.text.startswith("/"):
        return

    uid = message.from_user.id
    mode = user_modes.get(uid)

    if not mode:
        bot.send_message(
            message.chat.id,
            "💜 Асосий менюдан керакли бўлимни танланг.",
            reply_markup=main_menu()
        )
        return

    query = message.text.strip()
    if not query:
        bot.send_message(message.chat.id, "Илтимос, номини ёзинг.")
        return

    user_modes.pop(uid, None)
    bot.send_message(message.chat.id, "🔎 Қидирилмоқда...")

    try:
        results = youtube_search(query)

        if results is None:
            bot.send_message(
                message.chat.id,
                "⚠️ YouTube API калити топилмади. .env файлини текширинг."
            )
            return

        if not results:
            bot.send_message(message.chat.id, "😕 Натижа топилмади.")
            return

        title = "🎵 Қўшиқ натижалари:" if mode == "music" else "🎬 Видео натижалари:"
        answer = title + "\n\n"

        for i, item in enumerate(results, 1):
            snippet = item.get("snippet", {})
            video_id = item.get("id", {}).get("videoId")
            if not video_id:
                continue

            name = html.escape(snippet.get("title", "Номсиз"))
            channel = html.escape(snippet.get("channelTitle", ""))
            link = f"https://www.youtube.com/watch?v={video_id}"

            answer += f"{i}. <b>{name}</b>\n"
            answer += f"👤 {channel}\n"
            answer += f"▶️ <a href='{link}'>Видеони очиш</a>\n\n"

        answer += "ℹ️ Фақат расмий ва рухсат берилган манбалардан фойдаланинг."

        bot.send_message(
            message.chat.id,
            answer,
            parse_mode="HTML",
            disable_web_page_preview=True,
            reply_markup=main_menu()
        )

    except requests.RequestException:
        bot.send_message(
            message.chat.id,
            "⚠️ Интернет ёки YouTube API билан боғланишда хато. Кейинроқ қайта урининг.",
            reply_markup=main_menu()
        )
    except Exception:
        bot.send_message(
            message.chat.id,
            "⚠️ Қидирувда хатолик юз берди.",
            reply_markup=main_menu()
        )

print("💜 ZUR NAVO BOT ISHGA TUSHDI!")
bot.infinity_polling(skip_pending=True)
