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

BOT_TOKEN = "8953459123:AAEK_l-6QL_iccHVF5_hKe1bpNjOKBrnf2g"

ADMIN_ID = 8831478927

DATA_FILE = "movies.json"

# ============================================================
# DATABASE
# ============================================================

def load_movies():
    if not os.path.exists(DATA_FILE):
        return {}

    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)

        if isinstance(data, dict):
            return data

        return {}

    except Exception as e:
        print("DATABASE XATOSI:", e)
        return {}


def save_movies(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(
                data,
                f,
                ensure_ascii=False,
                indent=4
            )
    except Exception as e:
        print("SAQLASH XATOSI:", e)


movies = load_movies()

# Foydalanuvchi holatlari
user_states = {}


# ============================================================
# YORDAMCHI FUNKSIYALAR
# ============================================================

def get_next_movie_id():
    numbers = []

    for movie_id in movies.keys():
        try:
            numbers.append(int(movie_id))
        except:
            pass

    return str(max(numbers or [0]) + 1)


def get_rating(movie):
    ratings = movie.get("ratings", [])

    if not ratings:
        return "Hali baho berilmagan ⭐"

    average = sum(ratings) / len(ratings)

    return f"{average:.1f}/5 ⭐"


# ============================================================
# START
# ============================================================

async def start(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    keyboard = [
        [
            InlineKeyboardButton(
                "🎬 Kinolar",
                callback_data="movies"
            ),
            InlineKeyboardButton(
                "🔎 Qidirish",
                callback_data="search"
            )
        ],
        [
            InlineKeyboardButton(
                "📦 Kino ombori",
                callback_data="warehouse"
            )
        ],
        [
            InlineKeyboardButton(
                "ℹ️ Yordam",
                callback_data="help"
            )
        ]
    ]

    if update.effective_user.id == ADMIN_ID:
        keyboard.append([
            InlineKeyboardButton(
                "⚙️ Admin panel",
                callback_data="admin"
            )
        ])

    await update.message.reply_text(
        "🎬 SHAXZOD CINEMA\n\n"
        "🍿 Kino izlash va tomosha qilish botiga xush kelibsiz!\n\n"
        "Kerakli bo‘limni tanlang 👇",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# /ADMIN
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

    await send_admin_panel(update)


async def send_admin_panel(target):

    keyboard = [
        [
            InlineKeyboardButton(
                "➕ Kino qo‘shish",
                callback_data="add_movie"
            )
        ],
        [
            InlineKeyboardButton(
                "📦 Kino ombori",
                callback_data="warehouse"
            )
        ],
        [
            InlineKeyboardButton(
                "📋 Kinolar",
                callback_data="movies"
            )
        ],
        [
            InlineKeyboardButton(
                "📊 Statistika",
                callback_data="stats"
            )
        ]
    ]

    if hasattr(target, "message"):
        message = target.message
    else:
        message = target

    await message.reply_text(
        "⚙️ SHAXZOD CINEMA — ADMIN PANEL\n\n"
        "Kerakli bo‘limni tanlang:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# KINOLAR
# ============================================================

async def show_movies(query):

    if not movies:
        await query.message.reply_text(
            "😔 Hozircha kinolar mavjud emas."
        )
        return

    keyboard = []

    for movie_id, movie in movies.items():

        if not isinstance(movie, dict):
            continue

        name = movie.get(
            "name",
            "Nomsiz kino"
        )

        keyboard.append([
            InlineKeyboardButton(
                f"🎬 {name}",
                callback_data=f"movie_{movie_id}"
            )
        ])

    if not keyboard:
        await query.message.reply_text(
            "😔 Kinolar topilmadi."
        )
        return

    keyboard.append([
        InlineKeyboardButton(
            "🏠 Bosh menyu",
            callback_data="home"
        )
    ])

    await query.message.reply_text(
        f"🎬 KINOLAR RO‘YXATI\n\n"
        f"📦 Jami: {len(keyboard) - 1} ta\n\n"
        "Kerakli kinoni tanlang:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# KINO OMBORI
# ============================================================

async def show_warehouse(query):

    total = len(movies)

    if total == 0:
        await query.message.reply_text(
            "📦 KINO OMBORI\n\n"
            "😔 Omborda hali kino yo‘q."
        )
        return

    keyboard = [
        [
            InlineKeyboardButton(
                "🎬 Barcha kinolar",
                callback_data="warehouse_all"
            )
        ],
        [
            InlineKeyboardButton(
                "🆕 Oxirgi qo‘shilganlar",
                callback_data="warehouse_new"
            )
        ],
        [
            InlineKeyboardButton(
                "🔎 Ombordan qidirish",
                callback_data="warehouse_search"
            )
        ]
    ]

    if query.from_user.id == ADMIN_ID:
        keyboard.append([
            InlineKeyboardButton(
                "➕ Kino qo‘shish",
                callback_data="add_movie"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "🏠 Bosh menyu",
            callback_data="home"
        )
    ])

    await query.message.reply_text(
        "📦 SHAXZOD CINEMA — KINO OMBORI\n\n"
        f"🎬 Jami kinolar: {total} ta\n\n"
        "Ombor bo‘limini tanlang:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# OMBOR — BARCHA KINOLAR
# ============================================================

async def warehouse_all(query):

    if not movies:
        await query.message.reply_text(
            "📦 Ombor bo‘sh."
        )
        return

    keyboard = []

    for movie_id, movie in movies.items():

        if not isinstance(movie, dict):
            continue

        name = movie.get(
            "name",
            "Nomsiz kino"
        )

        keyboard.append([
            InlineKeyboardButton(
                f"🎬 {name}",
                callback_data=f"movie_{movie_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "⬅️ Omborga qaytish",
            callback_data="warehouse"
        )
    ])

    await query.message.reply_text(
        f"📦 KINO OMBORI\n\n"
        f"🎬 Jami: {len(movies)} ta\n\n"
        "Kinoni tanlang:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# OMBOR — OXIRGI KINOLAR
# ============================================================

async def warehouse_new(query):

    items = list(movies.items())

    items = items[-10:]
    items.reverse()

    keyboard = []

    for movie_id, movie in items:

        if not isinstance(movie, dict):
            continue

        name = movie.get(
            "name",
            "Nomsiz kino"
        )

        keyboard.append([
            InlineKeyboardButton(
                f"🆕 {name}",
                callback_data=f"movie_{movie_id}"
            )
        ])

    keyboard.append([
        InlineKeyboardButton(
            "⬅️ Omborga qaytish",
            callback_data="warehouse"
        )
    ])

    await query.message.reply_text(
        "🆕 OXIRGI QO‘SHILGAN KINOLAR\n\n"
        "Kerakli kinoni tanlang:",
        reply_markup=InlineKeyboardMarkup(keyboard)
    )


# ============================================================
# KINO QIDIRISH
# ============================================================

async def search_movies(query):

    user_states[
        query.from_user.id
    ] = "search"

    await query.message.reply_text(
        "🔎 KINO QIDIRISH\n\n"
        "Kino nomini yozing.\n\n"
        "Masalan:\n"
        "Avatar"
    )


# ============================================================
# OMBORDAN QIDIRISH
# ============================================================

async def warehouse_search(query):

    user_states[
        query.from_user.id
    ] = "warehouse_search"

    await query.message.reply_text(
        "🔎 OMBORDAN QIDIRISH\n\n"
        "Kino nomini yozing:"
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

    print("BUTTON:", data)

    # ========================================================
    # HOME
    # ========================================================

    if data == "home":

        keyboard = [
            [
                InlineKeyboardButton(
                    "🎬 Kinolar",
                    callback_data="movies"
                ),
                InlineKeyboardButton(
                    "🔎 Qidirish",
                    callback_data="search"
                )
            ],
            [
                InlineKeyboardButton(
                    "📦 Kino ombori",
                    callback_data="warehouse"
                )
            ],
            [
                InlineKeyboardButton(
                    "ℹ️ Yordam",
                    callback_data="help"
                )
            ]
        ]

        if query.from_user.id == ADMIN_ID:
            keyboard.append([
                InlineKeyboardButton(
                    "⚙️ Admin panel",
                    callback_data="admin"
                )
            ])

        await query.message.reply_text(
            "🎬 SHAXZOD CINEMA\n\n"
            "Kerakli bo‘limni tanlang 👇",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ========================================================
    # MOVIES
    # ========================================================

    elif data == "movies":

        await show_movies(query)

    # ========================================================
    # SEARCH
    # ========================================================

    elif data == "search":

        await search_movies(query)

    # ========================================================
    # WAREHOUSE
    # ========================================================

    elif data == "warehouse":

        await show_warehouse(query)

    # ========================================================
    # WAREHOUSE ALL
    # ========================================================

    elif data == "warehouse_all":

        await warehouse_all(query)

    # ========================================================
    # WAREHOUSE NEW
    # ========================================================

    elif data == "warehouse_new":

        await warehouse_new(query)

    # ========================================================
    # WAREHOUSE SEARCH
    # ========================================================

    elif data == "warehouse_search":

        await warehouse_search(query)

    # ========================================================
    # HELP
    # ========================================================

    elif data == "help":

        await query.message.reply_text(
            "ℹ️ SHAXZOD CINEMA\n\n"
            "🎬 Kinolar — barcha kinolar\n"
            "🔎 Qidirish — kino nomi orqali qidirish\n"
            "📦 Kino ombori — kinolar bazasi\n"
            "⭐ Reyting — kino baholash\n\n"
            "⚙️ Admin yangi kinolar qo‘sha oladi."
        )

    # ========================================================
    # ADMIN
    # ========================================================

    elif data == "admin":

        if query.from_user.id != ADMIN_ID:
            await query.message.reply_text(
                "❌ Siz admin emassiz."
            )
            return

        keyboard = [
            [
                InlineKeyboardButton(
                    "➕ Kino qo‘shish",
                    callback_data="add_movie"
                )
            ],
            [
                InlineKeyboardButton(
                    "📦 Kino ombori",
                    callback_data="warehouse"
                )
            ],
            [
                InlineKeyboardButton(
                    "📋 Kinolar",
                    callback_data="movies"
                )
            ],
            [
                InlineKeyboardButton(
                    "📊 Statistika",
                    callback_data="stats"
                )
            ]
        ]

        await query.message.reply_text(
            "⚙️ ADMIN PANEL\n\n"
            "Kerakli bo‘limni tanlang:",
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    # ========================================================
    # ADD MOVIE
    # ========================================================

    elif data == "add_movie":

        if query.from_user.id != ADMIN_ID:
            return

        user_states[
            query.from_user.id
        ] = {
            "step": "name"
        }

        await query.message.reply_text(
            "➕ KINO QO‘SHISH\n\n"
            "1️⃣ Kino nomini yozing:"
        )

    # ========================================================
    # STATS
    # ========================================================

    elif data == "stats":

        if query.from_user.id != ADMIN_ID:
            return

        total_ratings = 0

        for movie in movies.values():

            if isinstance(movie, dict):

                ratings = movie.get(
                    "ratings",
                    []
                )

                total_ratings += len(ratings)

        await query.message.reply_text(
            "📊 SHAXZOD CINEMA STATISTIKA\n\n"
            f"🎬 Kinolar: {len(movies)} ta\n"
            f"⭐ Baholar: {total_ratings} ta"
        )

    # ========================================================
    # MOVIE
    # ========================================================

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

    # ========================================================
    # RATING
    # ========================================================

    elif data.startswith("rate_"):

        parts = data.split("_")

        if len(parts) == 3:

            movie_id = parts[1]

            try:
                rating = int(parts[2])
            except ValueError:
                return

            await rate_movie(
                query,
                movie_id,
                rating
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

    if not isinstance(movie, dict):

        await query.message.reply_text(
            "❌ Kino ma'lumotida xatolik."
        )

        return

    name = movie.get(
        "name",
        "Nomsiz kino"
    )

    year = movie.get(
        "year",
        "Noma'lum"
    )

    genre = movie.get(
        "genre",
        "Noma'lum"
    )

    rating_text = get_rating(movie)

    text = (
        f"🎬 {name}\n\n"
        f"📅 Yil: {year}\n"
        f"🎭 Janr: {genre}\n"
        f"⭐ Reyting: {rating_text}\n\n"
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
        ]

    ]

    try:

        await query.message.reply_video(
            video=movie["file_id"],
            caption=text,
            reply_markup=InlineKeyboardMarkup(keyboard)
        )

    except Exception as e:

        print(
            "VIDEO XATOSI:",
            e
        )

        await query.message.reply_text(
            text,
            reply_markup=InlineKeyboardMarkup(keyboard)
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

    movie[
        "user_ratings"
    ][user_id] = rating

    movie[
        "ratings"
    ] = list(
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
# MATN XABARLARI
# ============================================================

async def messages(
    update: Update,
    context: ContextTypes.DEFAULT_TYPE
):

    user_id = update.effective_user.id

    text = (
        update.message.text or ""
    ).strip()

    state = user_states.get(
        user_id
    )

    # ========================================================
    # SEARCH
    # ========================================================

    if state == "search" or state == "warehouse_search":

        user_states.pop(
            user_id,
            None
        )

        if not text:

            await update.message.reply_text(
                "❌ Kino nomini yozing."
            )

            return

        results = []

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
                "🔎 Boshqa nom bilan qidirib ko‘ring."
            )

            return

        keyboard = []

        for movie_id, movie in results:

            keyboard.append([
                InlineKeyboardButton(
                    f"🎬 {movie.get('name', 'Nomsiz')}",
                    callback_data=f"movie_{movie_id}"
                )
            ])

        await update.message.reply_text(
            f"🔎 Qidiruv natijalari: {len(results)} ta\n\n"
            "Kerakli kinoni tanlang:",
            reply_markup=InlineKeyboardMarkup(
                keyboard
            )
        )

        return

    # ========================================================
    # ADMIN MOVIE ADD
    # ========================================================

    if user_id == ADMIN_ID:

        # NAME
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

        # YEAR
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

        # GENRE
        if (
            isinstance(state, dict)
            and state.get("step") == "genre"
        ):

            state["genre"] = text
            state["step"] = "video"

            await update.message.reply_text(
                "🎥 4️⃣ Endi kino videosini yuboring.\n\n"
                "Videoni Telegramga video sifatida yuboring."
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

    if not isinstance(state, dict):

        await update.message.reply_text(
            "❌ Avval /admin → ➕ Kino qo‘shish orqali boshlang."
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

        "file_id": file_id,

        "ratings": [],

        "user_ratings": {}

    }

    save_movies(movies)

    user_states.pop(
        user_id,
        None
    )

    await update.message.reply_text(
        "✅ KINO OMBORGA QO‘SHILDI!\n\n"
        f"🎬 Nomi: {state['name']}\n"
        f"📅 Yili: {state['year']}\n"
        f"🎭 Janri: {state['genre']}\n"
        f"🆔 ID: {movie_id}\n\n"
        f"📦 Ombordagi jami kino: {len(movies)} ta"
    )


# ============================================================
# /CANCEL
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
        "Yangi amal boshlash uchun /start ni bosing."
    )


# ============================================================
# BOTNI ISHGA TUSHIRISH
# ============================================================

def main():

    print(
        "🎬 SHAXZOD CINEMA ishga tushdi!"
    )

    print(
        f"📦 Omborda {len(movies)} ta kino bor."
    )

    app = (
        Application
        .builder()
        .token(BOT_TOKEN)
        .build()
    )

    # /start
    app.add_handler(
        CommandHandler(
            "start",
            start
        )
    )

    # /admin
    app.add_handler(
        CommandHandler(
            "admin",
            admin_command
        )
    )

    # /cancel
    app.add_handler(
        CommandHandler(
            "cancel",
            cancel
        )
    )

    # Tugmalar
    app.add_handler(
        CallbackQueryHandler(
            buttons
        )
    )

    # Video
    app.add_handler(
        MessageHandler(
            filters.VIDEO,
            video_handler
        )
    )

    # Oddiy matn
    app.add_handler(
        MessageHandler(
            filters.TEXT & ~filters.COMMAND,
            messages
        )
    )

    print(
        "🤖 Bot Telegramda kutmoqda..."
    )

    app.run_polling(
        drop_pending_updates=True
    )


# ============================================================
# START BOT
# ============================================================

if __name__ == "__main__":
    main()