import telebot
from telebot import types
import yt_dlp
import tempfile
import os
import threading

# ====== SO'ZNING TOKENINI BU YERGA QO'Y ======
TOKEN = "7224162566:AAG37ep3aAEx5UsxcR8nAMlD3dPg6a0U0nQ"
bot = telebot.TeleBot(TOKEN)

# /start va menyu
@bot.message_handler(commands=['start'])
def start(msg):
    markup = types.ReplyKeyboardMarkup(resize_keyboard=True)
    markup.add(types.KeyboardButton("🔎 Qo'shiq qidir"), types.KeyboardButton("📥 Oxirgi buyruqlar"))
    bot.send_message(msg.chat.id,
                     "Salom! Men Song-like botman. Qo'shiq nomini yoz yoki /search <nom> buyruğidan foydalan.",
                     reply_markup=markup)

# /search qoʻmori: `/search Bohemian Rhapsody` kabi ishlaydi
@bot.message_handler(commands=['search'])
def cmd_search(message):
    query = message.text.partition(' ')[2].strip()
    if not query:
        bot.send_message(message.chat.id, "Iltimos: /search <qo'shiq nomi> tarzida yoz.")
        return
    threading.Thread(target=download_and_send, args=(message.chat.id, query)).start()

# Oddiy matn: foydalanuvchi to'g'ridan-to'g'ri qo'shiq nomini yozsa ham qidiradi
@bot.message_handler(func=lambda m: True)
def handle_text(m):
    text = m.text.strip()
    if text == "🔎 Qo'shiq qidir":
        bot.send_message(m.chat.id, "Qo'shiq nomini yozing (masalan: Shape of You - Ed Sheeran) yoki /search <nom>")
        return
    # boshqa tugmalarni qo'llab-quvvatlash
    # agar foydalanuvchi qo'shiq nomini yozsa - qidiramiz
    threading.Thread(target=download_and_send, args=(m.chat.id, text)).start()

def download_and_send(chat_id, query):
    try:
        # bildirish
        msg = bot.send_message(chat_id, f"🔎 Qidirilyapti: {query}\n⏳ Iltimos kuting...")

        # vaqtinchalik papka
        with tempfile.TemporaryDirectory() as tmpdir:
            outtmpl = os.path.join(tmpdir, "%(title)s.%(ext)s")
            ydl_opts = {
                'format': 'bestaudio/best',
                'outtmpl': outtmpl,
                'noplaylist': True,
                'quiet': True,
                # FFmpeg yordamida mp3 ga o'girilsin (ffmpeg talab qilinadi)
                'postprocessors': [{
                    'key': 'FFmpegExtractAudio',
                    'preferredcodec': 'mp3',
                    'preferredquality': '192'
                }],
                # ytsearch1 qidiruvi: birinchi natijani oladi
                'default_search': 'ytsearch1',
            }
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                # bu yerda 'query' bo'yicha YouTube qidiradi va yuklaydi
                info = ydl.extract_info(query, download=True)
                # agar izlash natijasi bo'lsa, info qaytadi; title va ext ni aniqlaymiz
                if 'entries' in info:
                    info = info['entries'][0]
                title = info.get('title', 'song')
                # fayl nomini topamiz (mp3 bo'ladi)
                # yt-dlp odatda original extni beradi, postprocessor mp3 qiladi
                # shuning uchun papkadan mp3 qidiramiz
                files = os.listdir(tmpdir)
                mp3_files = [f for f in files if f.lower().endswith('.mp3')]
                if not mp3_files:
                    bot.send_message(chat_id, "⚠️ Audio topilmadi yoki yuklashda xatolik yuz berdi.")
                    return
                file_path = os.path.join(tmpdir, mp3_files[0])

                # audio yuborish
                bot.send_chat_action(chat_id, 'upload_audio')
                with open(file_path, 'rb') as audio:
                    bot.send_audio(chat_id, audio, title=title)
                bot.delete_message(chat_id, msg.message_id)
                bot.send_message(chat_id, f"✅ Qo'shiq: {title}")
    except Exception as e:
        bot.send_message(chat_id, f"❌ Xatolik: {e}")

if __name__ == "__main__":
    print("Bot ishga tushmoqda...")
    bot.polling(none_stop=True)