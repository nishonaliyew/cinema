import json
import os

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    ContextTypes,
    filters,
)

# ============================================================
# SOZLAMALAR
# ============================================================

BOT_TOKEN = os.getenv("BOT_TOKEN", "")
ADMIN_ID = int(os.getenv("ADMIN_ID", "8831478927"))
SUPABASE_URL = os.getenv("SUPABASE_URL", "").rstrip("/")
SUPABASE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
DATA_FILE = "movies.json"

# ============================================================
# BO'LIMLAR
# ============================================================

CATEGORIES = {
    "uzbek": "🇺🇿 O‘zbek kinolari",
    "foreign": "🌍 Chet kinolar",
    "war": "⚔️ Jahon urushi",
    "cartoon": "🧸 Multfilmlar",
}

# ============================================================
# SUPABASE DATABASE
# ============================================================

import requests

def _headers():
    return {"apikey": SUPABASE_KEY, "Authorization": f"Bearer {SUPABASE_KEY}", "Content-Type": "application/json"}

def _sb_get(path):
    r=requests.get(f"{SUPABASE_URL}/rest/v1/{path}", headers=_headers(), timeout=15); r.raise_for_status(); return r.json()

def _sb_post(path, payload):
    h={**_headers(), "Prefer":"resolution=merge-duplicates,return=minimal"}
    r=requests.post(f"{SUPABASE_URL}/rest/v1/{path}", headers=h, json=payload, timeout=20); r.raise_for_status()

def load_movies():
    try:
        rows=_sb_get("movies?select=id,data")
        data={str(x["id"]):x["data"] for x in rows}
        if data: return data
        if os.path.exists(DATA_FILE):
            with open(DATA_FILE,"r",encoding="utf-8") as f: seed=json.load(f)
            if isinstance(seed,dict) and seed:
                save_movies(seed); return seed
        return {}
    except Exception as e:
        print("SUPABASE LOAD XATOSI:",e); return {}

def save_movies(data):
    try:
        old={str(x["id"]) for x in _sb_get("movies?select=id")}
        new={str(x) for x in data.keys()}
        for movie_id in old-new:
            r=requests.delete(f"{SUPABASE_URL}/rest/v1/movies?id=eq.{movie_id}",headers=_headers(),timeout=15); r.raise_for_status()
        rows=[{"id":str(k),"data":v} for k,v in data.items()]
        if rows: _sb_post("movies",rows)
    except Exception as e:
        print("SUPABASE SAVE XATOSI:",e)

def load_users():
    try: return {int(x["id"]) for x in _sb_get("users?select=id")}
    except Exception as e: print("SUPABASE USERS LOAD XATOSI:",e); return set()

def register_user_full(user):
    users.add(int(user.id))
    try:
        _sb_post("users",[{"id":int(user.id),"name":user.full_name or "","username":user.username or ""}])
    except Exception as e: print("SUPABASE USER SAVE XATOSI:",e)

movies=load_movies()

# Foydalanuvchi holatlari
user_states = {}

# Foydalanuvchilar
users = load_users()


# ============================================================
# YORDAMCHI FUNKSIYALAR
# ============================================================

def get_next_movie_id():
    numeric_ids = []

    for movie_id in movies.keys():
        if str(movie_id).isdigit():
            numeric_ids.append(int(movie_id))

    return str(max(numeric_ids or [0]) + 1)


def get_average_rating(movie):
    ratings = movie.get("ratings", [])

    if not ratings:
        return 0

    return sum(ratings) / len(ratings)


def register_user(user_id):
    users.add(user_id)


def get_category(movie):
    """
    Eski kinolarda category bo'lmasa,
    genre asosida taxminiy bo'lim beradi.
    """

    category = movie.get("category")

    if category in CATEGORIES:
        return category

    genre = str(movie.get("genre", "")).casefold()

    if "mult" in genre or "cartoon" in genre:
        return "cartoon"

    if "urush" in genre or "war" in genre:
        return "war"

    if (
        "chet" in genre
        or "jahon kino" in genre
        or "jahon kinosi" in genre
        or "foreign" in genre
    ):
        return "foreign"

    return "uzbek"


def category_count(category):
    count = 0

    for movie in movies.values():
        if isinstance(movie, dict):
            if get_category(movie) == category:
                count += 1

    return count


# ============================================================
# BOSH MENYU
# ============================================================

def main_keyboard(user_id):

    keyboard = [
        [
            InlineKeyboardButton(
                "🇺🇿 O‘zbek kinolari",
                callback_data="cat_uzbek"
            ),
            InlineKeyboardButton(
                "🌍 Chet kinolar",
                callback_data="cat_foreign"
            )
        ],
        [
            InlineKeyboardButton(
                "⚔️ Jahon urushi",
                callback_data="cat_war"
            ),
            InlineKeyboardButton(
                "🧸 Multfilmlar",
                callback_data="cat_cartoon"
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 Qidirish",
                callback_data="search"
            ),
            InlineKeyboardButton(
                "⭐ Reyting",
                callback_data="top"
            )
        ],
        [
            InlineKeyboardButton(
                "ℹ️ Yordam",
                callback_data="help"
            )
        ]
    ]

    if user_id == ADMIN_ID:
        keyboard.append([
            InlineKeyboardButton(
                "⚙️ Admin panel",
                callback_data="admin"
            )
        ])

    return InlineKeyboardMarkup(keyboard)


# ============================================================
# START
# ============================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    register_user_full(update.effective_user)

    await update.message.reply_text(
        "🎬 SHAXZOD CINEMA\n\n"
        "🍿 Kino omboriga xush kelibsiz!\n\n"
        f"📦 Omborda: {len(movies)} ta kino\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=main_keyboard(
            update.effective_user.id
        )
    )


# ============================================================
# ADMIN
# ============================================================

async def admin_command(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    if update.effective_user.id != ADMIN_ID:
        await update.message.reply_text(
            "❌ Siz admin emassiz."
        )
        return

    await send_admin_panel(
        update.message
    )


async def send_admin_panel(message):

    keyboard = [
        [
            InlineKeyboardButton(
                "➕ Kino qo‘shish",
                callback_data="add_movie"
            )
        ],
        [
            InlineKeyboardButton(
                "📋 Kino ombori",
                callback_data="admin_movies"
            )
        ],
        [
            InlineKeyboardButton(
                "🗑️ Kino o‘chirish",
                callback_data="delete_movie"
            )
        ],
        [
            InlineKeyboardButton(
                "📊 Statistika",
                callback_data="stats"
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ Bosh menyu",
                callback_data="home"
            )
        ]
    ]

    await message.reply_text(
        "⚙️ SHAXZOD CINEMA — ADMIN PANEL\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=InlineKeyboardMarkup(
            keyboard
        )
    )


# ============================================================
# BO'LIM KINOLARINI KO'RSATISH
# ============================================================

async def show_category(
    query,
    category
):

    if category not in CATEGORIES:
        return

    category_name = CATEGORIES[category]

    keyboard = []

    for movie_id, movie in movies.items():

        if not isinstance(movie, dict):
            continue

        if get_category(movie) != category:
            continue

        name = movie.get(
            "name",
            "Nomsiz kino"
        )

        keyboard.append([
            InlineKeyboardButton(
                f"🎬 {name}  [{movie_id}]",
                callback_data=f"movie_{movie_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "⬅️ Bosh menyu",
            callback_data="home"
        )
    ])

    count = category_count(category)

    if count == 0:

        await query.message.reply_text(
            f"{category_name}\n\n"
            "😔 Bu bo‘limda hozircha kino yo‘q.",
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

        return

    await query.message.reply_text(
        f"{category_name}\n\n"
        f"📦 Jami: {count} ta kino\n\n"
        "Kinoni tanlang:",
        reply_markup=InlineKeyboardMarkup(
            keyboard
        )
    )


# ============================================================
# KINO YUBORISH
# ============================================================

async def send_movie(
    query,
    movie_id
):

    if movie_id not in movies:

        await query.message.reply_text(
            "❌ Kino topilmadi."
        )

        return

    movie = movies[movie_id]

    ratings = movie.get(
        "ratings",
        []
    )

    if ratings:

        average = sum(ratings) / len(ratings)

        rating_text = (
            f"{average:.1f}/5 ⭐ "
            f"({len(ratings)} ta baho)"
        )

    else:

        rating_text = (
            "Hali baho berilmagan ⭐"
        )

    views = movie.get(
        "views",
        0
    )

    category = get_category(movie)

    text = (
        f"🎬 {movie.get('name', 'Nomsiz')}\n\n"
        f"🆔 ID: {movie_id}\n"
        f"📁 Bo‘lim: {CATEGORIES.get(category, 'Nomaʼlum')}\n"
        f"📅 Yil: {movie.get('year', 'Nomaʼlum')}\n"
        f"🎭 Janr: {movie.get('genre', 'Nomaʼlum')}\n"
        f"⭐ Reyting: {rating_text}\n"
        f"👁️ Ko‘rishlar: {views}\n\n"
        "🍿 Yaxshi tomosha!"
    )

    keyboard = [
        [
            InlineKeyboardButton(
                "⭐ 1",
                callback_data=f"rate_{movie_id}_1"
            ),
            InlineKeyboardButton(
                "⭐ 2",
                callback_data=f"rate_{movie_id}_2"
            ),
            InlineKeyboardButton(
                "⭐ 3",
                callback_data=f"rate_{movie_id}_3"
            )
        ],
        [
            InlineKeyboardButton(
                "⭐ 4",
                callback_data=f"rate_{movie_id}_4"
            ),
            InlineKeyboardButton(
                "⭐ 5",
                callback_data=f"rate_{movie_id}_5"
            )
        ],
        [
            InlineKeyboardButton(
                "⬅️ Bosh menyu",
                callback_data="home"
            )
        ]
    ]

    # Ko'rishlar
    movie["views"] = views + 1

    save_movies(movies)

    try:

        await query.message.reply_video(
            video=movie["file_id"],
            caption=text,
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

    except Exception as e:

        print(
            "VIDEO XATOSI:",
            e
        )

        await query.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )


# ============================================================
# REYTING
# ============================================================

async def rate_movie(
    query,
    movie_id,
    rating
):

    if movie_id not in movies:

        await query.answer(
            "❌ Kino topilmadi!",
            show_alert=True
        )

        return

    if rating < 1 or rating > 5:

        await query.answer(
            "❌ Noto‘g‘ri reyting!",
            show_alert=True
        )

        return

    movie = movies[movie_id]

    if "user_ratings" not in movie:
        movie["user_ratings"] = {}

    user_id = str(
        query.from_user.id
    )

    movie["user_ratings"][user_id] = rating

    movie["ratings"] = list(
        movie["user_ratings"].values()
    )

    save_movies(movies)

    average = sum(
        movie["ratings"]
    ) / len(
        movie["ratings"]
    )

    await query.answer(
        f"⭐ {rating}/5 baho qabul qilindi!"
    )

    await query.message.reply_text(
        "✅ Baho qabul qilindi!\n\n"
        f"🎬 {movie.get('name', 'Kino')}\n"
        f"⭐ Reyting: {average:.1f}/5\n"
        f"👥 Baholar soni: {len(movie['ratings'])}"
    )


# ============================================================
# TOP REYTING
# ============================================================

async def show_top_movies(query):

    rated_movies = []

    for movie_id, movie in movies.items():

        if not isinstance(movie, dict):
            continue

        ratings = movie.get(
            "ratings",
            []
        )

        if ratings:

            average = get_average_rating(
                movie
            )

            rated_movies.append(
                (
                    average,
                    movie_id,
                    movie
                )
            )

    if not rated_movies:

        await query.message.reply_text(
            "⭐ Hozircha hech qaysi "
            "kinoga baho berilmagan."
        )

        return

    rated_movies.sort(
        key=lambda x: x[0],
        reverse=True
    )

    keyboard = []

    for average, movie_id, movie in rated_movies[:10]:

        keyboard.append([
            InlineKeyboardButton(
                f"⭐ {average:.1f} — "
                f"{movie.get('name', 'Nomsiz')}",
                callback_data=f"movie_{movie_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "⬅️ Bosh menyu",
            callback_data="home"
        )
    ])

    await query.message.reply_text(
        "⭐ ENG YUQORI REYTINGDAGI KINOLAR\n\n"
        "🏆 TOP 10:",
        reply_markup=InlineKeyboardMarkup(
            keyboard
        )
    )


# ============================================================
# QIDIRUV
# ============================================================

async def search_movie_text(
    update,
    text
):

    text = text.strip()

    if not text:

        await update.message.reply_text(
            "❌ Kino nomi yoki ID yozing."
        )

        return

    results = []

    # ID orqali qidirish
    if text in movies:

        movie = movies[text]

        if isinstance(movie, dict):

            results.append(
                (
                    text,
                    movie
                )
            )

    # Nomi orqali qidirish
    if not results:

        search_text = text.casefold()

        for movie_id, movie in movies.items():

            if not isinstance(movie, dict):
                continue

            name = str(
                movie.get(
                    "name",
                    ""
                )
            )

            if search_text in name.casefold():

                results.append(
                    (
                        movie_id,
                        movie
                    )
                )

    if not results:

        await update.message.reply_text(
            f"😔 «{text}» bo‘yicha kino topilmadi.\n\n"
            "Kino nomini yoki ID raqamini "
            "tekshirib qayta urinib ko‘ring."
        )

        return

    keyboard = []

    for movie_id, movie in results:

        keyboard.append([
            InlineKeyboardButton(
                f"🎬 {movie.get('name', 'Nomsiz')} "
                f"[ID: {movie_id}]",
                callback_data=f"movie_{movie_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "⬅️ Bosh menyu",
            callback_data="home"
        )
    ])

    await update.message.reply_text(
        f"🔎 Natijalar: {len(results)} ta\n\n"
        "Kinoni tanlang:",
        reply_markup=InlineKeyboardMarkup(
            keyboard
        )
    )


# ============================================================
# ADMIN KINO QO'SHISH — BO'LIM TANLASH
# ============================================================

async def ask_category(
    query
):

    keyboard = [
        [
            InlineKeyboardButton(
                "🇺🇿 O‘zbek kinolari",
                callback_data="addcat_uzbek"
            )
        ],
        [
            InlineKeyboardButton(
                "🌍 Chet kinolar",
                callback_data="addcat_foreign"
            )
        ],
        [
            InlineKeyboardButton(
                "⚔️ Jahon urushi",
                callback_data="addcat_war"
            )
        ],
        [
            InlineKeyboardButton(
                "🧸 Multfilmlar",
                callback_data="addcat_cartoon"
            )
        ],
        [
            InlineKeyboardButton(
                "❌ Bekor qilish",
                callback_data="admin"
            )
        ]
    ]

    await query.message.reply_text(
        "📁 KINO BO‘LIMINI TANLANG:",
        reply_markup=InlineKeyboardMarkup(
            keyboard
        )
    )


# ============================================================
# BUTTONLAR
# ============================================================

async def buttons(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    query = update.callback_query

    await query.answer()

    data = query.data

    print(
        "BUTTON:",
        data
    )

    # --------------------------------------------------------
    # BOSH MENYU
    # --------------------------------------------------------

    if data == "home":

        await query.message.reply_text(
            "🎬 SHAXZOD CINEMA\n\n"
            f"📦 Omborda: {len(movies)} ta kino\n\n"
            "Kerakli bo‘limni tanlang:",
            reply_markup=main_keyboard(
                query.from_user.id
            )
        )

    # --------------------------------------------------------
    # 4 TA BO'LIM
    # --------------------------------------------------------

    elif data.startswith("cat_"):

        category = data.replace(
            "cat_",
            "",
            1
        )

        await show_category(
            query,
            category
        )

    # --------------------------------------------------------
    # QIDIRISH
    # --------------------------------------------------------

    elif data == "search":

        user_states[
            query.from_user.id
        ] = "search"

        await query.message.reply_text(
            "🔎 QIDIRISH\n\n"
            "Kino nomini yoki ID raqamini yozing.\n\n"
            "Masalan:\n"
            "Borilar\n"
            "yoki\n"
            "1"
        )

    # --------------------------------------------------------
    # TOP
    # --------------------------------------------------------

    elif data == "top":

        await show_top_movies(
            query
        )

    # --------------------------------------------------------
    # YORDAM
    # --------------------------------------------------------

    elif data == "help":

        await query.message.reply_text(
            "ℹ️ SHAXZOD CINEMA\n\n"
            "🇺🇿 O‘zbek kinolari — o‘zbek kinolari\n"
            "🌍 Chet kinolar — chet el kinolari\n"
            "⚔️ Jahon urushi — urush mavzusidagi kinolar\n"
            "🧸 Multfilmlar — multfilmlar\n\n"
            "🔎 Qidirish — kino nomi yoki ID orqali\n"
            "⭐ Reyting — eng yuqori baholangan kinolar\n\n"
            "💡 Masalan, qidiruvga 5 yozsangiz, "
            "ID 5 bo‘lgan kino chiqadi."
        )

    # --------------------------------------------------------
    # ADMIN PANEL
    # --------------------------------------------------------

    elif data == "admin":

        if query.from_user.id != ADMIN_ID:

            await query.message.reply_text(
                "❌ Siz admin emassiz."
            )

            return

        await send_admin_panel(
            query.message
        )

    # --------------------------------------------------------
    # KINO QO'SHISH
    # --------------------------------------------------------

    elif data == "add_movie":

        if query.from_user.id != ADMIN_ID:
            return

        user_states[
            query.from_user.id
        ] = {
            "step": "category"
        }

        await ask_category(
            query
        )

    # --------------------------------------------------------
    # YANGI KINO BO'LIMI
    # --------------------------------------------------------

    elif data.startswith("addcat_"):

        if query.from_user.id != ADMIN_ID:
            return

        category = data.replace(
            "addcat_",
            "",
            1
        )

        if category not in CATEGORIES:
            return

        user_states[
            query.from_user.id
        ] = {
            "step": "name",
            "category": category
        }

        await query.message.reply_text(
            f"📁 Bo‘lim: {CATEGORIES[category]}\n\n"
            "1️⃣ Kino nomini yozing:"
        )

    # --------------------------------------------------------
    # ADMIN KINOLAR
    # --------------------------------------------------------

    elif data == "admin_movies":

        if query.from_user.id != ADMIN_ID:
            return

        if not movies:

            await query.message.reply_text(
                "📦 Ombor bo‘sh."
            )

            return

        keyboard = []

        for movie_id, movie in movies.items():

            if not isinstance(movie, dict):
                continue

            keyboard.append([
                InlineKeyboardButton(
                    f"🎬 {movie.get('name', 'Nomsiz')} "
                    f"[{movie_id}]",
                    callback_data=f"movie_{movie_id}"
                )
            ])

        keyboard.append([
            InlineKeyboardButton(
                "⬅️ Admin panel",
                callback_data="admin"
            )
        ])

        await query.message.reply_text(
            f"📋 KINO OMBORI\n\n"
            f"Jami: {len(movies)} ta",
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

    # --------------------------------------------------------
    # KINO O'CHIRISH
    # --------------------------------------------------------

    elif data == "delete_movie":

        if query.from_user.id != ADMIN_ID:
            return

        if not movies:

            await query.message.reply_text(
                "📦 Omborda kino yo‘q."
            )

            return

        keyboard = []

        for movie_id, movie in movies.items():

            if not isinstance(movie, dict):
                continue

            keyboard.append([
                InlineKeyboardButton(
                    f"🗑️ {movie.get('name', 'Nomsiz')} "
                    f"[ID: {movie_id}]",
                    callback_data=f"confirm_delete_{movie_id}"
                )
            ])

        keyboard.append([
            InlineKeyboardButton(
                "⬅️ Admin panel",
                callback_data="admin"
            )
        ])

        await query.message.reply_text(
            "🗑️ KINO O‘CHIRISH\n\n"
            "O‘chirmoqchi bo‘lgan kinoni tanlang:",
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

    # --------------------------------------------------------
    # O'CHIRISHNI TASDIQLASH
    # --------------------------------------------------------

    elif data.startswith("confirm_delete_"):

        if query.from_user.id != ADMIN_ID:
            return

        movie_id = data.replace(
            "confirm_delete_",
            "",
            1
        )

        if movie_id not in movies:

            await query.message.reply_text(
                "❌ Kino topilmadi."
            )

            return

        movie = movies[movie_id]

        keyboard = [
            [
                InlineKeyboardButton(
                    "✅ Ha, o‘chirish",
                    callback_data=f"delete_yes_{movie_id}"
                ),
                InlineKeyboardButton(
                    "❌ Bekor qilish",
                    callback_data="delete_movie"
                )
            ]
        ]

        await query.message.reply_text(
            "⚠️ KINONI O‘CHIRISH\n\n"
            f"🎬 {movie.get('name', 'Nomsiz')}\n\n"
            "Rostdan ham o‘chirmoqchimisiz?",
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

    # --------------------------------------------------------
    # O'CHIRISH
    # --------------------------------------------------------

    elif data.startswith("delete_yes_"):

        if query.from_user.id != ADMIN_ID:
            return

        movie_id = data.replace(
            "delete_yes_",
            "",
            1
        )

        if movie_id not in movies:

            await query.message.reply_text(
                "❌ Kino topilmadi."
            )

            return

        movie_name = movies[movie_id].get(
            "name",
            "Nomsiz"
        )

        del movies[movie_id]

        save_movies(
            movies
        )

        await query.message.reply_text(
            "✅ KINO O‘CHIRILDI!\n\n"
            f"🎬 {movie_name}\n"
            f"🆔 ID: {movie_id}"
        )

    # --------------------------------------------------------
    # STATISTIKA
    # --------------------------------------------------------

    elif data == "stats":

        if query.from_user.id != ADMIN_ID:
            return

        total_ratings = 0
        total_views = 0

        for movie in movies.values():

            if not isinstance(movie, dict):
                continue

            total_ratings += len(
                movie.get(
                    "ratings",
                    []
                )
            )

            total_views += int(
                movie.get(
                    "views",
                    0
                )
            )

        await query.message.reply_text(
            "📊 SHAXZOD CINEMA STATISTIKA\n\n"
            f"🎬 Kinolar: {len(movies)} ta\n"
            f"👥 Foydalanuvchilar: {len(users)} ta\n"
            f"⭐ Baholar: {total_ratings} ta\n"
            f"👁️ Ko‘rishlar: {total_views} ta\n\n"
            f"🇺🇿 O‘zbek: {category_count('uzbek')} ta\n"
            f"🌍 Chet: {category_count('foreign')} ta\n"
            f"⚔️ Urush: {category_count('war')} ta\n"
            f"🧸 Multfilm: {category_count('cartoon')} ta"
        )

    # --------------------------------------------------------
    # KINO
    # --------------------------------------------------------

    elif data.startswith("movie_"):

        movie_id = data.replace(
            "movie_",
            "",
            1
        )

        await send_movie(
            query,
            movie_id
        )

    # --------------------------------------------------------
    # REYTING
    # --------------------------------------------------------

    elif data.startswith("rate_"):

        parts = data.split("_")

        if len(parts) == 3:

            movie_id = parts[1]

            try:
                rating = int(
                    parts[2]
                )

            except ValueError:
                return

            await rate_movie(
                query,
                movie_id,
                rating
            )


# ============================================================
# MATN XABARLARI
# ============================================================

async def messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    register_user_full(update.effective_user)

    user_id = update.effective_user.id

    text = (
        update.message.text or ""
    ).strip()

    state = user_states.get(
        user_id
    )

    # --------------------------------------------------------
    # QIDIRUV
    # --------------------------------------------------------

    if state == "search":

        user_states.pop(
            user_id,
            None
        )

        await search_movie_text(
            update,
            text
        )

        return

    # --------------------------------------------------------
    # ADMIN
    # --------------------------------------------------------

    if user_id == ADMIN_ID:

        # KINO NOMI

        if (
            isinstance(state, dict)
            and state.get("step") == "name"
        ):

            state["name"] = text
            state["step"] = "year"

            await update.message.reply_text(
                "📅 2️⃣ Kino yilini yozing.\n\n"
                "Masalan: 2025"
            )

            return

        # YIL

        if (
            isinstance(state, dict)
            and state.get("step") == "year"
        ):

            state["year"] = text
            state["step"] = "genre"

            await update.message.reply_text(
                "🎭 3️⃣ Kino janrini yozing.\n\n"
                "Masalan: Komediya"
            )

            return

        # JANR

        if (
            isinstance(state, dict)
            and state.get("step") == "genre"
        ):

            state["genre"] = text
            state["step"] = "video"

            await update.message.reply_text(
                "🎥 4️⃣ Endi kino videosini yuboring.\n\n"
                "Videoni Telegramga video qilib yuboring."
            )

            return


# ============================================================
# VIDEO QABUL QILISH
# ============================================================

async def video_handler(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    if user_id != ADMIN_ID:

        await update.message.reply_text(
            "❌ Faqat admin kino qo‘sha oladi."
        )

        return

    state = user_states.get(
        user_id
    )

    if not isinstance(
        state,
        dict
    ):

        await update.message.reply_text(
            "❌ Avval Admin panel → "
            "Kino qo‘shishdan boshlang."
        )

        return

    if state.get("step") != "video":

        await update.message.reply_text(
            "❌ Hozir kino qabul qilinmayapti."
        )

        return

    video = update.message.video

    file_id = video.file_id

    movie_id = get_next_movie_id()

    movies[movie_id] = {

        "name": state["name"],

        "year": state["year"],

        "genre": state["genre"],

        "category": state["category"],

        "file_id": file_id,

        "ratings": [],

        "user_ratings": {},

        "views": 0
    }

    save_movies(
        movies
    )

    category_name = CATEGORIES[
        state["category"]
    ]

    user_states.pop(
        user_id,
        None
    )

    await update.message.reply_text(
        "✅ KINO MUVAFFAQIYATLI QO‘SHILDI!\n\n"
        f"🎬 Nomi: {state['name']}\n"
        f"📁 Bo‘lim: {category_name}\n"
        f"📅 Yili: {state['year']}\n"
        f"🎭 Janri: {state['genre']}\n"
        f"🆔 ID: {movie_id}\n\n"
        "📦 Kino omborga saqlandi."
    )


# ============================================================
# CANCEL
# ============================================================

async def cancel(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_states.pop(
        update.effective_user.id,
        None
    )

    await update.message.reply_text(
        "❌ Amal bekor qilindi.\n\n"
        "Qaytadan boshlash uchun /start bosing."
    )


# ============================================================
# BOTNI ISHGA TUSHIRISH
# ============================================================

def build_application():
    if not BOT_TOKEN: raise RuntimeError("BOT_TOKEN environment variable topilmadi")
    app=Application.builder().token(BOT_TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("admin", admin_command))
    app.add_handler(CommandHandler("cancel", cancel))
    app.add_handler(CallbackQueryHandler(buttons))
    app.add_handler(MessageHandler(filters.VIDEO, video_handler))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, messages))
    return app

def main():
    app=build_application()
    app.run_polling(drop_pending_updates=True)

if __name__ == "__main__":
    main()
