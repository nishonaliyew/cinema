import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from telegram import Update
from telegram.ext import Application

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import bot


if not bot.BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN environment variable is not set")

application: Application = (
    Application.builder()
    .token(bot.BOT_TOKEN)
    .build()
)

application.add_handler(bot.CommandHandler("start", bot.start))
application.add_handler(bot.CommandHandler("admin", bot.admin_command))
application.add_handler(bot.CommandHandler("cancel", bot.cancel))
application.add_handler(bot.CallbackQueryHandler(bot.buttons))
application.add_handler(bot.MessageHandler(bot.filters.VIDEO, bot.video_handler))
application.add_handler(bot.MessageHandler(bot.filters.TEXT & ~bot.filters.COMMAND, bot.messages))


@asynccontextmanager
async def lifespan(app: FastAPI):
    await application.initialize()
    await application.start()
    yield
    await application.stop()
    await application.shutdown()


app = FastAPI(title="Shaxzod Cinema Bot", lifespan=lifespan)


@app.get("/")
async def home():
    return {
        "status": "ok",
        "bot": "SHAXZOD CINEMA",
        "message": "Vercel webhook server is running"
    }


@app.get("/api/setup")
async def setup_webhook():
    public_url = os.getenv("PUBLIC_URL") or os.getenv("VERCEL_PROJECT_PRODUCTION_URL") or os.getenv("VERCEL_URL")
    if not public_url:
        return {"ok": False, "error": "PUBLIC_URL/VERCEL_URL topilmadi"}

    if not public_url.startswith("http"):
        public_url = "https://" + public_url

    webhook_url = public_url.rstrip("/") + "/api/webhook"
    secret = os.getenv("WEBHOOK_SECRET") or None
    await application.bot.set_webhook(
        url=webhook_url,
        secret_token=secret,
        drop_pending_updates=True,
    )
    return {"ok": True, "webhook": webhook_url}


@app.post("/api/webhook")
async def webhook(request: Request):
    expected_secret = os.getenv("WEBHOOK_SECRET")
    if expected_secret:
        received_secret = request.headers.get("X-Telegram-Bot-Api-Secret-Token")
        if received_secret != expected_secret:
            return {"ok": False, "error": "Unauthorized"}

    data = await request.json()
    update = Update.de_json(data, application.bot)
    await application.process_update(update)
    return {"ok": True}
