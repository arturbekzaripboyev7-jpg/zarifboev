# ✍️ Dasturchi blogi — Django REST Framework loyihasi

> Dasturlash va ta'lim haqida qisqa maqolalar

REST API (Django REST Framework) va unga ulangan bir sahifali frontend'dan iborat o'quv loyihasi.
Frontend ma'lumotlarni API'dan `fetch()` orqali olib, brauzerning o'zida chizadi (client side rendering).

**Asosiy sahifalar:** `/` — sayt, `/api/` — API, `/api/docs/` — Swagger, `/api/redoc/` — Redoc, `/admin/` — admin panel.

## O'quv dasturi mavzulari loyihada

| Mavzu | Loyihada qayerda |
|---|---|
| Server side va client side rendering | `templates/index.html` + `static/js/app.js` — CSR; `/admin/` — SSR namunasi |
| MBni loyihalash | `posts/models.py`: `Category` 1 → ∞ `Post` (ForeignKey), `Post.owner` → `User` |
| Loyiha va sozlamalar | `blog_project/settings.py` — ilovalar, DRF, statik/media, xavfsizlik |
| Model, View, Serializer | `models.py`, `serializers.py` (`ModelSerializer`, validatsiya: `validate_title`), `views.py` (`ModelViewSet`) |
| Routerlar | `posts/urls.py` — `DefaultRouter` |
| Autentifikatsiya | JWT (JSON Web Token, `djangorestframework-simplejwt`): `POST /api/auth/token/` (access + refresh), `POST /api/auth/token/refresh/`, `POST /api/auth/register/` |
| Ruxsatlar | `posts/permissions.py` — `IsOwnerOrReadOnly` — ko'rish hammaga, o'zgartirish faqat egasiga |
| Filtrlash, qidiruv, tartiblash | `DjangoFilterBackend` (`category`), `SearchFilter` (`?search=`) (kursorli sahifalashda tartib `-created` bilan qat'iy) |
| Pagination va throttling | `CursorPagination` — `?cursor=...` (lenta uchun); throttling: mehmon 60/min, foydalanuvchi 300/min; `like` amali uchun alohida `ScopedRateThrottle` (30/min), ro'yxatdan o'tish uchun 10/soat |
| Statik fayllar | `static/` (CSS, JS) → `collectstatic` → WhiteNoise orqali beriladi |
| Qo'shimcha amal (`@action`) | `POST /api/posts/<id>/like/` |
| API testlari | `posts/tests.py` — 12 ta test (`APITestCase`) |
| Hujjatlashtirish | `drf-spectacular`: `/api/docs/` (Swagger), `/api/redoc/` (Redoc), `/api/schema/` |
| API xavfsizligi | `SECRET_KEY`/`DEBUG`/`ALLOWED_HOSTS` muhit o'zgaruvchilarida, HTTPS cookie, CSRF, CORS, parol validatsiyasi, throttling |
| Deploy | `render.yaml`, `build.sh`, `gunicorn`, `WhiteNoise` |

## Ma'lumotlar bazasi

```
Category                    Post
┌──────────────┐            ┌──────────────────────────┐
│ id           │ 1        ∞ │ id                       │
│ name         │────────────│ category_id (FK)         │
└──────────────┘            │ title, ...               │
                            │ owner_id (FK → User)     │
                            └──────────────────────────┘
```

**Post** modelining maydonlari:

| Maydon | Turi | Ma'nosi |
|---|---|---|
| `category` | ForeignKey → `Category` | Ruknlar |
| `title` | CharField | Sarlavha |
| `body` | TextField | Matn |
| `likes` | PositiveIntegerField | Yoqtirishlar |
| `owner` | ForeignKey → `User` | Qo'shgan foydalanuvchi |
| `created` | DateTimeField | Qo'shilgan vaqti |

## Loyiha tuzilmasi

```
dasturchi-blogi-drf/
├── manage.py
├── requirements.txt       # kerakli kutubxonalar
├── build.sh, render.yaml  # hostingga joylash sozlamalari
├── .env.example           # muhit o'zgaruvchilari namunasi
├── blog_project/
│   ├── settings.py        # sozlamalar
│   └── urls.py            # asosiy URL'lar, Swagger/Redoc
├── posts/
│   ├── models.py          # Category va Post modellari
│   ├── serializers.py     # JSON <-> model, validatsiya
│   ├── views.py           # ViewSet'lar, qo'shimcha amallar
│   ├── urls.py            # Router va auth manzillari
│   ├── permissions.py     # Ruxsatlar
│   ├── pagination.py      # Sahifalash
│   ├── admin.py           # Admin panel
│   ├── tests.py           # 12 ta API testi
│   ├── migrations/
│   └── management/commands/seed.py   # demo ma'lumotlar
├── templates/index.html   # sahifa skeleti
└── static/
    ├── css/style.css      # dizayn
    └── js/app.js          # frontend mantiqi (fetch, render)
```

## Kompyuterda ishga tushirish

Python 3.12 yoki undan yangi versiya kerak.

```bash
# 1. Virtual muhit
python -m venv .venv
.venv\Scripts\activate          # Windows
# source .venv/bin/activate      # macOS / Linux

# 2. Kutubxonalar
pip install -r requirements.txt

# 3. Ma'lumotlar bazasi va demo ma'lumotlar
python manage.py migrate
python manage.py seed

# 4. Serverni ishga tushirish
python manage.py runserver
```

Brauzerda: http://127.0.0.1:8000/ — sayt, http://127.0.0.1:8000/api/docs/ — Swagger.

Admin panel uchun: `python manage.py createsuperuser`, so'ng http://127.0.0.1:8000/admin/

Testlarni ishga tushirish:

```bash
python manage.py test
```

### Demo foydalanuvchilar (`seed` buyrug'i yaratadi)

| Login | Parol | Roli |
|---|---|---|
| `demo` | `demo12345` | oddiy foydalanuvchi |
| `ali` | `ali12345` | oddiy foydalanuvchi |

## API manzillari

| Metod | Manzil | Vazifasi | Kim uchun |
|---|---|---|---|
| GET | `/api/categories/` | Ruknlar ro'yxati | hamma |
| GET | `/api/posts/` | Maqolalar ro'yxati (qidiruv, filtr, sahifalash) | hamma |
| POST | `/api/posts/` | Yangi maqola qo'shish | kirgan foydalanuvchi |
| GET | `/api/posts/<id>/` | Bitta yozuv | hamma |
| PUT / PATCH | `/api/posts/<id>/` | Tahrirlash | faqat egasi |
| DELETE | `/api/posts/<id>/` | O'chirish | faqat egasi |
| POST | `/api/posts/<id>/like/` | ♥ Yoqdi | kirgan foydalanuvchi |
| POST | `/api/auth/token/` | Login → access va refresh token | hamma |
| POST | `/api/auth/token/refresh/` | Yangi access token | hamma |
| POST | `/api/auth/register/` | Ro'yxatdan o'tish | hamma |
| GET | `/api/auth/me/` | Joriy foydalanuvchi | kirgan foydalanuvchi |

Qidiruv va filtr namunasi: `curl "http://127.0.0.1:8000/api/posts/?search=..."`

### Autentifikatsiya namunasi

```bash
# 1) Token olish
curl -X POST http://127.0.0.1:8000/api/auth/token/ \
     -H "Content-Type: application/json" \
     -d '{"username": "demo", "password": "demo12345"}'
# Javob: {"refresh": "eyJ...", "access": "eyJ..."}

# 2) Token bilan so'rov
curl http://127.0.0.1:8000/api/auth/me/ -H "Authorization: Bearer <access>"
```

## GitHub'ga joylash

1. https://github.com → **New repository** → nomini kiriting (masalan `dasturchi-blogi-drf`) → **Create repository**.
2. Loyiha papkasida terminal oching va quyidagilarni bajaring (`<login>` o'rniga GitHub loginingiz):

```bash
git init
git add .
git commit -m "Dasturchi blogi - DRF loyihasi"
git branch -M main
git remote add origin https://github.com/<login>/dasturchi-blogi-drf.git
git push -u origin main
```

Git o'rnatilmagan bo'lsa: repo sahifasida **uploading an existing file** havolasini bosib, zip ichidagi
**fayl va papkalarni** (zip faylning o'zini emas) sudrab tashlang va **Commit changes** bosing.

## Internetga chiqarish (Render.com, bepul)

1. https://render.com saytida **GitHub orqali** ro'yxatdan o'ting.
2. **New +** → **Blueprint** → GitHub repo'ingizni tanlang. Render `render.yaml` faylini o'zi o'qiydi.
3. `DJANGO_SUPERUSER_PASSWORD` so'ralganda admin panel uchun parol kiriting → **Apply**.
4. 3–5 daqiqada sayt tayyor bo'ladi: `https://dasturchi-blogi-xxxx.onrender.com` (aniq manzil Render panelida ko'rinadi).
   Admin panelga `admin` login va siz kiritgan parol bilan kirasiz.

Blueprint o'rniga qo'lda sozlash: **New +** → **Web Service** → repo, so'ng:

| Sozlama | Qiymat |
|---|---|
| Runtime | Python 3 |
| Build Command | `bash build.sh` |
| Start Command | `gunicorn blog_project.wsgi:application` |
| Instance Type | Free |
| Environment | `PYTHON_VERSION` = `3.13.5`, `SECRET_KEY` = uzun tasodifiy matn, `DEBUG` = `False`, `DJANGO_SUPERUSER_PASSWORD` = admin paroli |

**Eslatmalar.** Bepul tarifda 15 daqiqa so'rov bo'lmasa servis "uxlab qoladi" — keyingi ochilish
taxminan 1 daqiqa davom etadi. SQLite bazasi bepul tarifda har qayta ishga tushishda boshlang'ich
(demo) holatga qaytadi. O'quv loyihasi uchun bu normal; doimiy saqlash uchun PostgreSQL ulanadi.

## Himoya uchun savollar

Loyihani topshirishda quyidagi savollarga o'z so'zlaringiz bilan javob bera olishingiz kerak:

1. Loyihada qaysi modellar bor va ular o'zaro qanday bog'langan? (`Category` → `Post`: ForeignKey, `on_delete`)
2. `PostSerializer` nima ish qiladi? `read_only_fields` va ``validate_title`` nima uchun kerak?
3. `PostViewSet` qaysi URL'larni hosil qiladi va bunda `DefaultRouter` qanday yordam beradi?
4. `perform_create` metodida `owner` qanday belgilanadi va nega u serializer'da faqat o'qiladi?
5. JWT qanday ishlaydi? Login'dan keyin so'rovlarga nima qo'shiladi?
6. `IsOwnerOrReadOnly` ruxsati qanday tekshiriladi? Begona foydalanuvchi o'chirmoqchi bo'lsa nima bo'ladi?
7. `CursorPagination` qanday ishlaydi va throttling (`429 Too Many Requests`) nima uchun kerak?
8. Frontend (CSR) ma'lumotlarni qanday oladi? Bu SSR'dan nimasi bilan farq qiladi?
9. Hostingda `DEBUG=False` va `SECRET_KEY` nega muhit o'zgaruvchisida saqlanadi?
