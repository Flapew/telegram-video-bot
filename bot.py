"""
Bot do Telegram para baixar vídeos do Instagram, TikTok e Facebook só com o link.

Como usar:
1. Fala com o @BotFather no Telegram e cria um bot novo com /newbot
2. Copia o token que ele te der
3. Cria um ficheiro .env na mesma pasta com:
   TELEGRAM_BOT_TOKEN=123456:ABC...
4. Instala as dependências:
   pip install -r requirements.txt
5. Corre o bot:
   python bot.py

O bot responde a /start e, quando mandas um link do Instagram, TikTok
ou Facebook, ele baixa o vídeo com o yt-dlp e devolve-te o ficheiro.

Atenção: usa só para vídeos teus, com autorização, ou de domínio
público. Respeita os direitos de autor e os termos de cada plataforma.
"""

import os
import re
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import yt_dlp

load_dotenv()

TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")

SUPPORTED_DOMAINS = [
    "instagram.com",
    "instagr.am",
    "tiktok.com",
    "vt.tiktok.com",
    "vm.tiktok.com",
    "facebook.com",
    "fb.watch",
    "fb.com",
]

URL_RE = re.compile(r"https?://\S+")


def is_supported(url: str) -> bool:
    url_lower = url.lower()
    return any(domain in url_lower for domain in SUPPORTED_DOMAINS)


async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "Olá! Manda-me um link do Instagram, TikTok ou Facebook "
        "que eu baixo o vídeo para ti.\n\n"
        "Exemplo: https://www.tiktok.com/@exemplo/video/123..."
    )


async def handle_link(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text or ""
    match = URL_RE.search(text)
    if not match:
        await update.message.reply_text("Manda um link válido, por favor.")
        return

    url = match.group(0)
    if not is_supported(url):
        await update.message.reply_text(
            "Esse link não parece ser do Instagram, TikTok ou Facebook. "
            "Tenta outro link."
        )
        return

    status = await update.message.reply_text("A baixar o vídeo, espera um pouco...")

    with tempfile.TemporaryDirectory() as tmp:
        out_template = str(Path(tmp) / "video.%(ext)s")
        ydl_opts = {
            "outtmpl": out_template,
            "format": "mp4/bestvideo+bestaudio/best",
            "merge_output_format": "mp4",
            "quiet": True,
            "noplaylist": True,
            "max_filesize": 45 * 1024 * 1024,  # Telegram ~50MB, fica com margem
        }
        try:
            with yt_dlp.YoutubeDL(ydl_opts) as ydl:
                info = ydl.extract_info(url, download=True)
                title = info.get("title", "vídeo") if info else "vídeo"

            files = list(Path(tmp).glob("video.*"))
            if not files:
                await status.edit_text("Não consegui encontrar o vídeo nesse link.")
                return

            video_path = files[0]
            await status.edit_text("Vídeo baixado, a enviar...")
            await update.message.reply_video(
                video=open(video_path, "rb"),
                caption=f"Pronto! {title}"[:1024],
            )
            await status.delete()
        except Exception as e:
            await status.edit_text(
                "Não consegui baixar esse vídeo. "
                "Pode ser um vídeo privado, com restrição, ou o link expirou.\n"
                f"Erro: {e}"
            )


def main():
    if not TOKEN:
        raise SystemExit(
            "Falta o TELEGRAM_BOT_TOKEN. Cria um ficheiro .env com "
            "TELEGRAM_BOT_TOKEN=o-teu-token-do-BotFather"
        )
    app = Application.builder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_link))
    print("Bot a correr... manda um link no Telegram.")
    app.run_polling()


if __name__ == "__main__":
    main()
