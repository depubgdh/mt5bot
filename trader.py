"""Savdo mantiqi."""
import asyncio
import logging
from datetime import datetime, timezone

import ai
import config
import news
import strategy

log = logging.getLogger("trader")

def closed_trades(deals):
    """Faqat bot ochgan va yopilgan savdolar."""
    ours = {d["positionId"]: d for d in deals
            if d.get("magic") == config.MAGIC and d.get("entryType") == "DEAL_ENTRY_IN"}
    out = []
    for d in deals:
        opened = ours.get(d.get("positionId"))
        if opened and d.get("entryType") == "DEAL_ENTRY_OUT":
            out.append({
                "side": "BUY" if opened["type"] == "DEAL_TYPE_BUY" else "SELL",
                "profit": round(d.get("profit", 0) + d.get("swap", 0) + d.get("commission", 0)
                                + opened.get("commission", 0), 2),
                "time": d["time"],
            })
    return sorted(out, key=lambda t: t["time"])

def today_stats(deals, now):
    entries = [d for d in deals if d.get("magic") == config.MAGIC
               and d.get("entryType") == "DEAL_ENTRY_IN" and d["time"].date() == now.date()]
    pnl = sum(t["profit"] for t in closed_trades(deals) if t["time"].date() == now.date())
    return len(entries), pnl

class Trader:
    def __init__(self, broker, notify):
        self.broker, self.notify = broker, notify
        self.running = False
        self.tasks = []
        self.peaks = {}
        self.lock = asyncio.Lock()
        self.last_message = None

    def start(self):
        if self.running:
            return
        self.running = True
        self.tasks = [asyncio.create_task(self._loop(self.analyze_once, config.ANALYZE_EVERY_SEC))]
        self.ensure_watch()

    def ensure_watch(self):
        if not getattr(self, "watcher", None) or self.watcher.done():
            self.watcher = asyncio.create_task(self._loop(self.watch_once, config.WATCH_EVERY_SEC))

    def stop(self):
        """Yangi savdo ochilmaydi, ochiqlari kuzatilaveradi."""
        self.running = False
        for t in self.tasks:
            t.cancel()
        self.tasks = []

    async def _loop(self, fn, every):
        while True:
            try:
                await fn()
            except Exception as e:
                log.exception("xato")
                await self.say(f"⚠️ Xato: {type(e).__name__}: {str(e)[:200]}")
            await asyncio.sleep(every)

    async def say(self, text):
        if text != self.last_message:  # bir xil xabar takrorlanmasin
            self.last_message = text
            await self.notify(text)

    async def analyze_once(self):
        async with self.lock:
            b = self.broker
            if await b.positions():
                return
            deals = await b.history()
            count, pnl = today_stats(deals, datetime.now(timezone.utc))
            if pnl <= -config.DAILY_LOSS_USD:
                return await self.say(f"🛑 Kunlik zarar limiti ({pnl:.2f}$). Ertagacha savdo yo'q.")
            if count >= config.MAX_TRADES_DAY:
                return await self.say("⏸ Bugungi savdolar soni tugadi.")
            try:
                event = await news.blackout(config.NEWS_BLACKOUT_MIN)
                titles = await news.headlines()
            except Exception:
                log.exception("news")
                return await self.say("⚠️ Yangiliklar olinmadi, savdo ochilmaydi.")
            if event:
                return await self.say(f"📰 Muhim yangilik yaqin: {event}. Kutamiz.")

            m15c = await b.candles("15m")
            m15, h1 = strategy.summary(m15c), strategy.summary(await b.candles("1h"))
            tech = strategy.technical_side(m15, h1)
            if tech == "WAIT":
                return await self.say("🔎 Aniq trend yo'q, kutamiz.")
            verdict = await ai.analyze({
                "M15": m15, "H1": h1, "texnik_signal": tech, "yangiliklar": titles,
                "oxirgi_savdolarimiz": [{"side": t["side"], "profit": t["profit"]}
                                        for t in closed_trades(deals)[-20:]],
            })
            side = strategy.final_side(tech, verdict, config.MIN_CONFIDENCE)
            head = f"Texnik: {tech} | AI: {verdict['action']} {verdict['confidence']}%\n{verdict['reason']}"
            if side == "WAIT" or not self.running:
                return await self.say("🔎 Savdo ochilmadi.\n" + head)

            price = await b.price()
            if price["ask"] - price["bid"] > config.MAX_SPREAD:
                return await self.say("↔️ Spred katta, kutamiz.")
            entry = price["ask"] if side == "BUY" else price["bid"]
            sl, tp = strategy.stop_prices(side, entry, m15["atr"], await b.value_per_unit(),
                                          config.MAX_LOSS_USD, config.TARGET_USD)
            await b.open(side, sl, tp)
            await self.say(f"✅ {side} {config.LOT} {b.symbol} @ {entry}\nSL {sl} | TP {tp}\n{head}")

    async def watch_once(self):
        async with self.lock:
            positions = await self.broker.positions()
            if not positions:
                self.peaks.clear()
                return
            m5 = await self.broker.candles("5m", 100)
            for p in positions:
                side = "BUY" if p["type"] == "POSITION_TYPE_BUY" else "SELL"
                profit = p.get("profit", 0)
                peak = self.peaks[p["id"]] = max(profit, self.peaks.get(p["id"], profit))
                reason = strategy.exit_reason(profit, peak, strategy.weakening(side, m5),
                                              config.TARGET_USD, config.EARLY_USD)
                if reason:
                    await self.broker.close(p["id"])
                    await self.say(f"💰 {side} yopildi ({reason}): taxminan {profit:.2f}$")

    async def close_all(self):
        self.stop()
        async with self.lock:
            positions = await self.broker.positions()
            for p in positions:
                await self.broker.close(p["id"])
            return len(positions)
