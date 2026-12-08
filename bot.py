import asyncio
import logging
import os
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from telegram import ReplyKeyboardMarkup, ReplyKeyboardRemove, Update
from telegram.ext import (Application, CommandHandler, ContextTypes, ConversationHandler,
                          MessageHandler, filters)

import config
from broker import Broker
from trader import Trader, closed_trades

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logging.getLogger("httpx").setLevel(logging.WARNING)  # token logga tushmasin
log = logging.getLogger("bot")

LOGIN, PASSWORD, SERVER = range(3)
KB = ReplyKeyboardMarkup([["▶️ Boshlash", "⏹ To'xtatish"], ["💼 Balans", "📊 Ochiq savdo"],
                          ["📜 Natijalar", "❌ Hammasini yopish"]], resize_keyboard=True)
broker = Broker()
trader = None
OWNER = filters.User(user_id=config.OWNER_ID) & filters.ChatType.PRIVATE

async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if broker.conn:
        await update.message.reply_text("Hisob ulangan.", reply_markup=KB)
        return ConversationHandler.END
    await update.message.reply_text("MT5 DEMO login raqamini yuboring:", reply_markup=ReplyKeyboardRemove())
    return LOGIN

async def get_login(update, ctx):
    text = update.message.text.strip()
    if not text.isdigit():
        await update.message.reply_text("Login faqat raqam bo'ladi. Qayta yuboring:")
        return LOGIN
    ctx.user_data["login"] = text
    await update.message.reply_text("Savdo parolini yuboring (xabar o'chiriladi):")
    return PASSWORD

async def get_password(update, ctx):
    ctx.user_data["password"] = update.message.text
    try:
        await update.message.delete()
    except Exception:
        await update.effective_chat.send_message("Parol xabarini o'zingiz o'chiring.")
    await update.effective_chat.send_message("Server nomi (masalan: Exness-MT5Trial7):")
    return SERVER

async def get_server(update, ctx):
    global trader
    server = update.message.text.strip()
    login, password = ctx.user_data.pop("login"), ctx.user_data.pop("password")
    chat = update.effective_chat
    await chat.send_message("⏳ Ulanyapman, 1-5 daqiqa...")
    try:
        info = await broker.connect(login, password, server)
    except Exception as e:
        log.warning("ulanish xatosi: %s", type(e).__name__)
        await chat.send_message(f"❌ Ulanmadi: {str(e)[:300]}\n/start bilan qayta urining.")
        return ConversationHandler.END

    async def notify(text):
        await ctx.bot.send_message(chat.id, text)

    trader = Trader(broker, notify)
    trader.ensure_watch()
    await chat.send_message(f"✅ Ulandi. Balans: {info['balance']} {info['currency']}. "
                            f"Symbol: {broker.symbol}\n▶️ Boshlash ni bosing.", reply_markup=KB)
    return ConversationHandler.END

async def cancel(update, ctx):
    ctx.user_data.clear()
    await update.message.reply_text("Bekor qilindi.")
    return ConversationHandler.END

async def menu(update, ctx):
    t, msg = update.message.text, update.message
    if not trader:
        return await msg.reply_text("Avval /start bilan hisobni ulang.")
    try:
        if t.startswith("▶"):
            trader.last_message = None
            trader.start()
            await msg.reply_text("Tahlil boshlandi.")
        elif t.startswith("⏹"):
            trader.stop()
            await msg.reply_text("Yangi savdo ochilmaydi. Ochiq savdo kuzatiladi.")
        elif t.startswith("💼"):
            i = await broker.info()
            await msg.reply_text(f"Balans: {i['balance']}\nEquity: {i['equity']} {i['currency']}")
        elif t.startswith("📊"):
            ps = await broker.positions()
            await msg.reply_text("\n".join(
                f"{p['type'].split('_')[-1]} {p['volume']} @ {p['openPrice']} → {p.get('profit', 0):.2f}$"
                for p in ps) or "Ochiq savdo yo'q.")
        elif t.startswith("📜"):
            trades = closed_trades(await broker.history())
            wins = sum(x["profit"] > 0 for x in trades)
            await msg.reply_text(f"14 kun: {len(trades)} savdo, {wins} tasi foydali, "
                                 f"jami {sum(x['profit'] for x in trades):.2f}$")
        elif t.startswith("❌"):
            await msg.reply_text(f"Yopildi: {await trader.close_all()} ta. Bot to'xtadi.")
    except Exception as e:
        log.exception("menu")
        await msg.reply_text(f"⚠️ {type(e).__name__}: {str(e)[:200]}")

class Health(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b"ok")

    def log_message(self, *args):
        pass

def build():
    app = Application.builder().token(config.BOT_TOKEN).build()
    text = OWNER & filters.TEXT & ~filters.COMMAND
    app.add_handler(ConversationHandler(
        entry_points=[CommandHandler("start", start, OWNER)],
        states={LOGIN: [MessageHandler(text, get_login)],
                PASSWORD: [MessageHandler(text, get_password)],
                SERVER: [MessageHandler(text, get_server)]},
        fallbacks=[CommandHandler("cancel", cancel, OWNER)],
    ))

    async def myid(update, ctx):
        await update.message.reply_text(f"Sizning ID: {update.effective_user.id}")

    app.add_handler(CommandHandler("id", myid))
    app.add_handler(MessageHandler(text, menu))
    return app

def main():
    missing = [n for n in ("BOT_TOKEN", "METAAPI_TOKEN", "GEMINI_API_KEY") if not getattr(config, n)]
    if missing:
        raise SystemExit("Yetishmayapti: " + ", ".join(missing))
    port = int(os.environ.get("PORT", "10000"))
    threading.Thread(target=ThreadingHTTPServer(("0.0.0.0", port), Health).serve_forever, daemon=True).start()
    asyncio.set_event_loop(asyncio.new_event_loop())
    build().run_polling()

if __name__ == "__main__":
    main()
