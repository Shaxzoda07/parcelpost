# Parcel Tracking — tuzatilgan loyiha

React + Vite Telegram Mini App, Django REST API, PostgreSQL va Telegram bot. Mijoz Mini App yoki botdan buyurtma yaratadi; admin va kuryer ishlarini Telegram bot/guruh orqali bajaradi.

## Muhim xavfsizlik

ZIP ichiga haqiqiy `.env`, bot tokeni, ma'lumotlar bazasi yoki `.venv` qo'shilmagan. Avvalgi ZIP ichida `.env` bor edi. Agar u ZIP boshqa odamga yuborilgan bo'lsa, BotFather orqali bot tokenini yangilang. `backend/.env.example` nusxasini `backend/.env` qilib, qiymatlarni to'ldiring. `frontend/.env.example` nusxasini `frontend/.env` qilib, API manzilini kiriting.

## 1. Backend — Windows

Python 3.12 tavsiya qilinadi.

```bat
cd backend
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py check
python manage.py runserver
```

Ikkinchi CMD oynasida botni ishga tushiring:

```bat
cd backend
.venv\Scripts\activate
python -m bot.main
```

## 2. Telegram sozlamalari

- `BOT_TOKEN`: BotFather bergan token.
- `ADMIN_IDS`: adminlarning Telegram numeric ID raqamlari (vergul bilan).
- `ADMIN_GROUP_ID`, `COURIER_GROUP_ID`: guruh ID raqamlari.
- Botni ikkala guruhga qo'shing va xabar yuborish huquqini bering.
- `WEBAPP_URL`: Netlify HTTPS manzili.
- Admin botga `/start` yuboradi. Kuryer qo'shish: `/addcourier TELEGRAM_ID | Ism Familiya | +998...`.
- Kuryerlar ro'yxati: `/couriers`. Kuryerni faolsizlantirish: `/delcourier TELEGRAM_ID`.
- Kuryer avval botga `/start` yuborsin. Admin uni faol kuryer sifatida ro'yxatdan o'tkazgandan keyin guruhdagi `Qabul qildim` tugmasi ishlaydi.

## 3. Frontend — Windows

```bat
cd frontend
npm install
npm run dev
```

`frontend/.env` ichida `VITE_API_URL=http://127.0.0.1:8000/api` bo'lsin. Telegram Mini App uchun HTTPS Netlify URL kerak.

## 4. Render backend

Web Service sozlamalari:
- Root Directory: `backend`
- Runtime: Python 3.12.7 (`runtime.txt`)
- Build: `pip install -r requirements.txt`
- Start: `gunicorn config.wsgi:application`
- Environment: `.env.example` dagi qiymatlarni Render Environment'ga kiriting; `DATABASE_URL` ni Render PostgreSQL Internal Database URL bilan to'ldiring; `DEBUG=False`; `ALLOWED_HOSTS` ga Render domenini yozing.
- Deploydan so'ng Shell'da `python manage.py migrate` bajaring.

Telegram bot uchun alohida Background Worker yarating:
- Root Directory: `backend`
- Build: `pip install -r requirements.txt`
- Start: `python -m bot.main`
- Web Service bilan bir xil environment variables.

## 5. Netlify frontend

- Base directory: `frontend`
- Build command: `npm run build`
- Publish directory: `dist`
- Environment variable: `VITE_API_URL=https://YOUR-RENDER-SERVICE.onrender.com/api`
- Netlify deploy bo'lgach, uning HTTPS URL'ini Render'dagi `WEBAPP_URL` va `CORS_ALLOWED_ORIGINS` ga qo'ying.

## 6. Ishlash tartibi

1. Mijoz botdagi tugma yoki Mini App orqali buyurtma yaratadi.
2. Buyurtma PostgreSQL bazaga saqlanadi va admin/kuryer guruhiga yuboriladi.
3. Admin `/addcourier` orqali kuryerlarni ro'yxatdan o'tkazadi.
4. Faol kuryer guruhdagi `Qabul qildim` tugmasini bosadi; buyurtma unga biriktiriladi.
5. Kuryer `Posilkani oldim` → `Yo'lga chiqdi` → `Manzilga yetib keldi` tugmalari bilan holatni yangilaydi.
6. Mijozga Telegram orqali xabar boradi; Mini App'da tracking va buyurtmalar tarixi ko'rinadi.

## 7. Tekshiruv eslatmalari

Python fayllari sintaksis tekshiruvidan o'tkazildi. Haqiqiy Telegram tokenlari, guruh ID'lari, Render PostgreSQL va Netlify deploy ma'lumotlarisiz tashqi servislar bilan jonli sinov qilib bo'lmaydi. `python manage.py check` va botni ishga tushirib, avval test buyurtma bilan tekshiring.
