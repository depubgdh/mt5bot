import os

def env(name, default=None):
    return os.environ.get(name, default)

BOT_TOKEN = env("BOT_TOKEN", "")
OWNER_ID = int(env("OWNER_ID") or 0)
METAAPI_TOKEN = env("METAAPI_TOKEN", "")
GEMINI_API_KEY = env("GEMINI_API_KEY", "")
GEMINI_MODEL = env("GEMINI_MODEL", "gemini-flash-latest")

LOT = float(env("LOT", "0.01"))
TARGET_USD = float(env("TARGET_USD", "20"))          # to'liq maqsad
EARLY_USD = float(env("EARLY_USD", "10"))            # shundan keyin erta yopish mumkin
MAX_LOSS_USD = float(env("MAX_LOSS_USD", "10"))      # bitta savdoda eng katta zarar
DAILY_LOSS_USD = float(env("DAILY_LOSS_USD", "30"))  # kunlik zarar limiti
MAX_TRADES_DAY = int(env("MAX_TRADES_DAY", "5"))
MIN_CONFIDENCE = int(env("MIN_CONFIDENCE", "65"))
NEWS_BLACKOUT_MIN = int(env("NEWS_BLACKOUT_MIN", "30"))
MAX_SPREAD = float(env("MAX_SPREAD", "0.60"))        # narx birligida
ANALYZE_EVERY_SEC = int(env("ANALYZE_EVERY_SEC", "900"))
WATCH_EVERY_SEC = int(env("WATCH_EVERY_SEC", "15"))
MAGIC = 770077
