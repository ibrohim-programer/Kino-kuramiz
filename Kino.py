import asyncio
import logging
import sqlite3

from aiogram import Bot, Dispatcher, F, Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    KeyboardButton,
    Message,
    ReplyKeyboardMarkup,
    ReplyKeyboardRemove,
)

# ──────────────────────────────────────────────
#  SOZLAMALAR
# ──────────────────────────────────────────────
BOT_TOKEN = "YOUR_BOT_TOKEN_HERE"
ADMIN_ID   = 123456789  
DB_PATH    = "kino.baza"

logging.basicConfig(level=logging.INFO)

# ──────────────────────────────────────────────
#  MA'LUMOTLAR BAZASI
# ──────────────────────────────────────────────
def init_db() -> None:
    """Jadval va ustunlarni yaratadi; eski bazani migration qiladi."""
    with sqlite3.connect(DB_PATH) as db:
        # Asosiy jadval (yangi o'rnatilganda)
        db.execute(
            """CREATE TABLE IF NOT EXISTS BAZA (
                id       INTEGER PRIMARY KEY AUTOINCREMENT,
                video_id TEXT    NOT NULL,
                name     TEXT    NOT NULL,
                views    INTEGER NOT NULL DEFAULT 0
            )"""
        )

        # ── MIGRATION: try/except bilan xavfsiz yangilanish ──
        try:
            db.execute("ALTER TABLE BAZA ADD COLUMN views INTEGER NOT NULL DEFAULT 0")
        except sqlite3.OperationalError:
            pass  # ustun allaqachon mavjud

        try:
            db.execute("ALTER TABLE BAZA ADD COLUMN video_id TEXT")
        except sqlite3.OperationalError:
            pass  # ustun allaqachon mavjud

        # Eski Vedio_id ustunidan ma'lumotlarni ko'chirish
        try:
            cols = [r[1] for r in db.execute("PRAGMA table_info(BAZA)").fetchall()]
            if "Vedio_id" in cols:
                db.execute("UPDATE BAZA SET video_id = Vedio_id WHERE video_id IS NULL OR video_id = ''")
        except Exception:
            pass

        try:
            db.execute("ALTER TABLE BAZA ADD COLUMN name TEXT")
            db.execute("UPDATE BAZA SET name = Name WHERE name IS NULL")
        except sqlite3.OperationalError:
            pass  # ustun allaqachon mavjud

        db.commit()
        print("✅ Baza tayyor (migration bajarildi).")


def db_add_movie(video_id: str, name: str) -> int:
    """Kino qo'shadi va yangi IDni qaytaradi."""
    with sqlite3.connect(DB_PATH) as db:
        cur = db.execute(
            "INSERT INTO BAZA (video_id, name) VALUES (?, ?)", (video_id, name)
        )
        db.commit()
        return cur.lastrowid


def db_delete_movie(movie_id: int) -> bool:
    """ID bo'yicha kinoni o'chiradi. Muvaffaqiyatli bo'lsa True qaytaradi."""
    with sqlite3.connect(DB_PATH) as db:
        cur = db.execute("DELETE FROM BAZA WHERE id = ?", (movie_id,))
        db.commit()
        return cur.rowcount > 0


def db_get_movie(movie_id: int):
    """video_id va name ni qaytaradi yoki None."""
    with sqlite3.connect(DB_PATH) as db:
        row = db.execute(
            "SELECT video_id, name FROM BAZA WHERE id = ?", (movie_id,)
        ).fetchone()
        if row and row[0] is not None:
            db.execute("UPDATE BAZA SET views = views + 1 WHERE id = ?", (movie_id,))
            db.commit()
            return row
        return None


def db_all_movies():
    """Barcha kinolar ro'yxatini (id, name, views) qaytaradi."""
    with sqlite3.connect(DB_PATH) as db:
        return db.execute(
            "SELECT id, name, views FROM BAZA ORDER BY id"
        ).fetchall()


# ──────────────────────────────────────────────
#  FSM HOLATLARI
# ──────────────────────────────────────────────
class AddMovie(StatesGroup):
    waiting_video = State()   # Admin video yuborishni kutadi
    waiting_name  = State()   # Admin kino nomini kiritishni kutadi


class DeleteMovie(StatesGroup):
    waiting_id = State()      # Admin o'chirish uchun IDni kiritishini kutadi


# ──────────────────────────────────────────────
#  KLAVIATURA
# ──────────────────────────────────────────────
ADMIN_KB = ReplyKeyboardMarkup(
    keyboard=[
        [
            KeyboardButton(text="📋 Kino qo'shish"),
            KeyboardButton(text="🗑 Kino o'chirish"),
        ],
        [
            KeyboardButton(text="📊 Kinolar ro'yxati"),
        ],
    ],
    resize_keyboard=True,
)

# ──────────────────────────────────────────────
#  ROUTER
# ──────────────────────────────────────────────
router = Router()


# ── /start ────────────────────────────────────
@router.message(Command("start"))
async def cmd_start(message: Message, state: FSMContext) -> None:
    await state.clear()
    if message.from_user.id == ADMIN_ID:
        await message.answer(
            "👋 Assalomu alaykum, Admin!\n\n"
            "Quyidagi tugmalardan birini tanlang:",
            reply_markup=ADMIN_KB,
        )
    else:
        await message.answer(
            "👋 Assalomu alaykum!\n\n"
            "🎬 Kino kodini yuboring va filmingizni tomosha qiling.",
            reply_markup=ReplyKeyboardRemove(),
        )


# ── /admin ────────────────────────────────────
@router.message(Command("admin"))
async def cmd_admin(message: Message, state: FSMContext) -> None:
    if message.from_user.id != ADMIN_ID:
        await message.answer("❌ Siz admin emassiz.")
        return
    await state.clear()
    await message.answer(
        "✅ Xush kelibsiz, Admin!\n\nQuyidagi tugmalardan birini tanlang:",
        reply_markup=ADMIN_KB,
    )


# ══════════════════════════════════════════════
#  KINO QO'SHISH  (3 ta qadam)
# ══════════════════════════════════════════════

@router.message(F.text == "📋 Kino qo'shish")
async def add_step1(message: Message, state: FSMContext) -> None:
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(AddMovie.waiting_video)
    await message.answer(
        "🎥 Iltimos, qo'shmoqchi bo'lgan kinoni yuboring:",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(AddMovie.waiting_video, F.video)
async def add_step2(message: Message, state: FSMContext) -> None:
    """Video qabul qilindi → nom so'raladi."""
    await state.update_data(video_id=message.video.file_id)
    await state.set_state(AddMovie.waiting_name)
    await message.answer("✍️ Endi kino nomini kiriting:")


@router.message(AddMovie.waiting_video)
async def add_step2_wrong(message: Message) -> None:
    """Admin video o'rniga boshqa narsa yuborsa."""
    await message.answer("⚠️ Iltimos, faqat video fayl yuboring.")


@router.message(AddMovie.waiting_name, F.text)
async def add_step3(message: Message, state: FSMContext) -> None:
    """Kino nomi qabul qilindi → bazaga yoziladi."""
    data = await state.get_data()
    movie_id = db_add_movie(data["video_id"], message.text.strip())
    await state.clear()
    await message.answer(
        f"✅ Kino muvaffaqiyatli qo'shildi!\n\n"
        f"🆔 Kod : <b>{movie_id}</b>\n"
        f"🎬 Nomi: <b>{message.text.strip()}</b>",
        parse_mode="HTML",
        reply_markup=ADMIN_KB,
    )


# ══════════════════════════════════════════════
#  KINO O'CHIRISH  (2 ta qadam)
# ══════════════════════════════════════════════

@router.message(F.text == "🗑 Kino o'chirish")
async def del_step1(message: Message, state: FSMContext) -> None:
    if message.from_user.id != ADMIN_ID:
        return
    await state.set_state(DeleteMovie.waiting_id)
    await message.answer(
        "🗂 O'chirmoqchi bo'lgan kino ID raqamini yuboring:",
        reply_markup=ReplyKeyboardRemove(),
    )


@router.message(DeleteMovie.waiting_id, F.text)
async def del_step2(message: Message, state: FSMContext) -> None:
    text = message.text.strip()
    if not text.isdigit():
        await message.answer("❌ ID faqat raqam bo'lishi kerak. Qayta kiriting:")
        return

    deleted = db_delete_movie(int(text))
    await state.clear()
    if deleted:
        await message.answer(
            f"🗑️ Kino (ID = {text}) muvaffaqiyatli o'chirildi.",
            reply_markup=ADMIN_KB,
        )
    else:
        await message.answer(
            f"❌ ID = {text} bo'lgan kino topilmadi.",
            reply_markup=ADMIN_KB,
        )


# ══════════════════════════════════════════════
#  KINOLAR RO'YXATI
# ══════════════════════════════════════════════

@router.message(F.text == "📊 Kinolar ro'yxati")
async def movie_list(message: Message) -> None:
    if message.from_user.id != ADMIN_ID:
        return

    movies = db_all_movies()
    if not movies:
        await message.answer("📭 Bazada hali hech qanday kino yo'q.")
        return

    lines = ["📊 <b>Kinolar ro'yxati:</b>\n"]
    for movie_id, name, views in movies:
        lines.append(
            f"🆔 <b>{movie_id}</b>  |  🎬 {name}  |  👁 <b>{views}</b> marta ko'rilgan"
        )

    # Telegram xabari 4096 belgidan oshib ketmasligi uchun bo'laklarga bo'lamiz
    text = "\n".join(lines)
    if len(text) <= 4096:
        await message.answer(text, parse_mode="HTML")
    else:
        chunk = ""
        for line in lines:
            if len(chunk) + len(line) + 1 > 4096:
                await message.answer(chunk, parse_mode="HTML")
                chunk = line
            else:
                chunk += ("\n" if chunk else "") + line
        if chunk:
            await message.answer(chunk, parse_mode="HTML")


# ══════════════════════════════════════════════
#  ODDIY FOYDALANUVCHI — KINO KODI
# ══════════════════════════════════════════════

@router.message(F.text)
async def user_get_movie(message: Message) -> None:
    text = message.text.strip()

    if not text.isdigit():
        await message.answer(
            "❌ Kino kodi faqat raqam bo'lishi kerak.\n"
            "Masalan: <code>1</code>",
            parse_mode="HTML",
        )
        return

    result = db_get_movie(int(text))
    if result:
        video_id, name = result
        await message.answer_video(video_id, caption=f"🎬 <b>{name}</b>", parse_mode="HTML")
    else:
        await message.answer("❌ Bu kino kodi mavjud emas. Kodni tekshiring.")


# ──────────────────────────────────────────────
#  MAIN
# ──────────────────────────────────────────────
async def main() -> None:
    init_db()

    bot = Bot(token=BOT_TOKEN)
    dp  = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)

    print("🚀 Bot ishga tushdi...")
    await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())


if __name__ == "__main__":
    asyncio.run(main())