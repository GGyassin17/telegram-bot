import requests
from bs4 import BeautifulSoup
from urllib.parse import quote_plus
from telegram import Update
from telegram.ext import ApplicationBuilder, MessageHandler, ContextTypes, filters

# 🟢 ضع هنا التوكن الخاص بالبوت
BOT_TOKEN = "8219500714:AAEyIdV1y1s2bTwMJv4dkDdK-2XTQ8tJAy4"

# 🟢 HEADERS
headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                  "AppleWebKit/537.36 (KHTML, like Gecko) "
                  "Chrome/124.0.0.0 Safari/537.36"
}


# 🧠 دالة جلب البيانات من الموقع
def get_videos(title):
    encoded_title = quote_plus(title)
    url = f'https://freshporno.net/search/{encoded_title}/'
    response = requests.get(url, headers=headers)
    if response.status_code != 200:
        return []

    soup = BeautifulSoup(response.text, "html.parser")
    videos = []
    blocks = soup.find_all("div", class_="thumbs-inner")

    for block in blocks:
        a_tag = block.find("a", href=True)
        img_tag = block.find("img")

        if not a_tag:
            continue

        # 🔗 رابط الفيديو
        link = a_tag["href"]
        if link.startswith("/"):
            link = "https://freshporno.net" + link

        # 🎬 عنوان الفيديو
        title_text = (
            a_tag.get("title")
            or (img_tag["alt"] if img_tag and img_tag.has_attr("alt") else "No title")
        )

        # 🖼️ الصورة المصغرة
        thumb = None
        if img_tag:
            for attr in ["data-src", "data-original", "src", "srcset"]:
                val = img_tag.get(attr)
                if val and not val.startswith("data:image"):
                    thumb = val.split()[0]
                    break
        if thumb:
            if thumb.startswith("//"):
                thumb = "https:" + thumb
            elif thumb.startswith("/"):
                thumb = "https://freshporno.net" + thumb

        # ⬇️ روابط التحميل
        download_links = {}
        try:
            vid_page = requests.get(link, headers=headers, timeout=10)
            if vid_page.status_code == 200:
                vid_soup = BeautifulSoup(vid_page.text, "html.parser")
                dl_block = vid_soup.find("ul", class_="download-list")
                if dl_block:
                    for li in dl_block.find_all("li"):
                        a = li.find("a", href=True)
                        if not a:
                            continue
                        text = li.get_text(strip=True).lower()
                        if "720" in text:
                            download_links["720p"] = a["href"]
                        elif "480" in text:
                            download_links["480p"] = a["href"]
                        else:
                            download_links["other"] = a["href"]
        except:
            pass

        videos.append({
            "title": title_text,
            "thumb": thumb,
            "link": link,
            "download_720p": download_links.get("720p"),
            "download_480p": download_links.get("480p"),
            "download_other": download_links.get("other"),
        })

    return videos


# 📩 دالة الاستجابة للرسائل
async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.message.text.strip()
    await update.message.reply_text(f"🔍 جاري البحث عن: {query} ...")

    results = get_videos(query)
    if not results:
        await update.message.reply_text("❌ لم يتم العثور على أي نتائج.")
        return

    # 🔁 إرسال أول 5 نتائج فقط لتجنب السبام
    for vid in results:
        caption = f"🎬 *{vid['title']}*\n\n🔗 [مشاهدة الفيديو]({vid['link']})"
        if vid["download_720p"]:
            caption += f"\n📹 [تحميل 720p]({vid['download_720p']})"
        if vid["download_480p"]:
            caption += f"\n📺 [تحميل 480p]({vid['download_480p']})"
        if vid["download_other"]:
            caption += f"\n⬇️ [رابط آخر]({vid['download_other']})"

        if vid["thumb"]:
            await update.message.reply_photo(photo=vid["thumb"], caption=caption, parse_mode="Markdown")
        else:
            await update.message.reply_text(caption, parse_mode="Markdown")

    await update.message.reply_text("✅ تم عرض النتائج.")


# 🚀 تشغيل البوت
if __name__ == "__main__":
    print("🤖 Bot is running...")
    app = ApplicationBuilder().token(BOT_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    app.run_polling()
