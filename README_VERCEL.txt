SHAXZOD CINEMA — VERCEL

1. GitHub'ga shu papkadagi fayllarni yuklang.
2. Vercel'da GitHub repository'ni Import qiling.
3. Environment Variables qo'shing:
   BOT_TOKEN = BotFather'dan yangi token
   ADMIN_ID = 8831478927
   WEBHOOK_SECRET = o'zingiz tanlagan uzun maxfiy so'z
   PUBLIC_URL = ixtiyoriy (Vercel URL avtomatik olinadi)
4. Deploy qiling.
5. Deploy bo'lgach brauzerda: https://SIZNING-DOMENINGIZ/api/setup manzilini bir marta oching.
6. Telegram'da botga /start yuboring.

MUHIM:
- BOT TOKENNI kodga yozmang.
- Vercel serverless fayl tizimi doimiy database emas. movies.json faqat boshlang'ich ma'lumot sifatida ishlaydi; admin qo'shgan/o'chirgan kinolar redeploy/cold instance paytida yo'qolishi mumkin. Doimiy kino ombori uchun keyin Redis/Postgres kabi database ulash kerak.
