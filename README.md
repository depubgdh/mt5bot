# XAUUSD demo bot

## Kerak bo'ladi
1. Telegram token: @BotFather -> /newbot
2. Exness MT5 DEMO: login, savdo paroli, server nomi
3. MetaApi token: https://app.metaapi.cloud/token (narxini tekshiring)
4. Gemini kalit: https://aistudio.google.com/apikey
5. GitHub (private repo) va Render (Starter tarif)

## Ishga tushirish
1. Shu papkadagi fayllarni GitHub private repoga yuklang.
2. Render -> New -> Blueprint -> repo.
3. BOT_TOKEN, METAAPI_TOKEN, GEMINI_API_KEY ni kiriting. OWNER_ID ga hozircha 0.
4. Botga /id yozing, chiqqan raqamni OWNER_ID ga qo'ying, qayta deploy qiling.
5. /start -> login, parol, server -> "Boshlash".

## Bilish kerak
- Server qayta ishga tushsa, /start va "Boshlash" ni qayta bosing. SL/TP brokerda saqlanadi,
  lekin erta yopish /start qilinmaguncha ishlamaydi.
- "O'rganish": oxirgi 14 kunlik savdo natijalari AI ga beriladi. Bu model o'qitish emas.
- Faqat demo hisob qabul qilinadi. Foyda kafolatlanmaydi.
- Sozlamalar (LOT, TARGET_USD, MAX_LOSS_USD va h.k.) config.py da.
