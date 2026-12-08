"""MetaApi orqali MT5."""
from datetime import datetime, timedelta, timezone

from metaapi_cloud_sdk import MetaApi

import config

class Broker:
    def __init__(self):
        self.api = self.account = self.conn = None
        self.symbol = None

    async def connect(self, login, password, server):
        self.api = self.api or MetaApi(config.METAAPI_TOKEN)
        accounts = await self.api.metatrader_account_api.get_accounts_with_infinite_scroll_pagination()
        account = next((a for a in accounts if str(a.login) == login and a.server == server), None)
        if account is None:
            account = await self.api.metatrader_account_api.create_account({
                "name": f"xau-{login}", "type": "cloud", "platform": "mt5",
                "login": login, "password": password, "server": server,
                "magic": config.MAGIC, "reliability": "regular", "keywords": ["Exness"],
            })
        else:
            await account.update({"name": account.name, "password": password, "server": server})
        await account.deploy()
        await account.wait_connected()
        conn = account.get_rpc_connection()
        await conn.connect()
        await conn.wait_synchronized()
        info = await conn.get_account_information()
        if info.get("type") != "ACCOUNT_TRADE_MODE_DEMO":
            await conn.close()
            await account.undeploy()
            raise ValueError("Bu demo hisob emas. Bot hozircha faqat demoda ishlaydi.")
        symbols = await conn.get_symbols()
        gold = sorted((s for s in symbols if s.upper().startswith("XAUUSD")), key=len)
        if not gold:
            raise ValueError("Hisobda XAUUSD topilmadi.")
        self.account, self.conn, self.symbol = account, conn, gold[0]
        return info

    async def candles(self, timeframe, limit=200):
        return await self.account.get_historical_candles(self.symbol, timeframe, None, limit)

    async def info(self):
        return await self.conn.get_account_information()

    async def price(self):
        return await self.conn.get_symbol_price(self.symbol, True)

    async def value_per_unit(self):
        spec = await self.conn.get_symbol_specification(self.symbol)
        return spec["contractSize"] * config.LOT

    async def positions(self):
        return [p for p in await self.conn.get_positions()
                if p.get("magic") == config.MAGIC and p["symbol"] == self.symbol]

    async def open(self, side, sl, tp):
        fn = self.conn.create_market_buy_order if side == "BUY" else self.conn.create_market_sell_order
        return await fn(self.symbol, config.LOT, sl, tp)

    async def close(self, position_id):
        return await self.conn.close_position(position_id)

    async def history(self, days=14):
        now = datetime.now(timezone.utc)
        r = await self.conn.get_deals_by_time_range(now - timedelta(days=days), now + timedelta(days=1))
        return r["deals"]
