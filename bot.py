import asyncio
from aiogram import Bot, Dispatcher, types
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, FSInputFile

TOKEN = "8627423530:AAHTF5TsJZbnO1izj9JySx3Xn3DeTLl2dYQ"
ADMIN_ID = 8283653320

bot = Bot(token=TOKEN)
dp = Dispatcher()

user_states = {}
users = set()
questions_count = 0

# --- КНОПКИ ---
def main_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="✏️ Написать вопрос 📝", callback_data="ask")],
        [InlineKeyboardButton(text="📊 Статистика бота", callback_data="stats")],
        [InlineKeyboardButton(text="📢 Объявление", callback_data="announce")]
    ])

def back_keyboard():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="⏪ Назад", callback_data="back")]
    ])

# --- START ---
@dp.message(lambda message: message.text == "/start")
async def start(message: types.Message):
    users.add(message.from_user.id)
    user_states[message.chat.id] = "idle"

    photo = FSInputFile("Start.jpg")

    text = (
        "👋 Приветствуем!\n\n"
        "Это обратная связь с NullSector_Connection\n\n"
        "📌 Пишите сюда свои вопросы\n"
        "Нажмите кнопку ниже 👇\n\n"
        "━━━━━━━━━━━━━━━\n"
        "⏳ Ответ: 5–10 минут\n"
        "📩 Отвечает администратор"
    )

    await message.answer_photo(photo, caption=text, reply_markup=main_keyboard())

# --- НАПИСАТЬ ВОПРОС ---
@dp.callback_query(lambda c: c.data == "ask")
async def ask(callback: types.CallbackQuery):
    user_states[callback.from_user.id] = "waiting"

    photo = FSInputFile("nas.jpg")

    await callback.message.answer_photo(
        photo,
        caption="📝 Напишите свой вопрос ниже 👇"
    )
    await callback.answer()

# --- СТАТИСТИКА ---
@dp.callback_query(lambda c: c.data == "stats")
async def stats(callback: types.CallbackQuery):
    text = (
        "📊 Статистика бота\n"
        "━━━━━━━━━━━━━━━\n\n"
        f"👥 Пользователей: {len(users)}\n"
        f"📝 Вопросов: {questions_count}"
    )

    await callback.message.answer(text, reply_markup=back_keyboard())
    await callback.answer()

# --- НАЗАД ---
@dp.callback_query(lambda c: c.data == "back")
async def back(callback: types.CallbackQuery):
    photo = FSInputFile("Start.jpg")

    await callback.message.answer_photo(
        photo,
        caption="🏠 Главное меню",
        reply_markup=main_keyboard()
    )
    await callback.answer()

# --- АДМИН МЕНЮ ---
@dp.callback_query(lambda c: c.data == "announce")
async def admin_menu(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        await callback.answer("❌ Нет доступа", show_alert=True)
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="📢 Объявить", callback_data="start_announce")]
    ])

    await callback.message.answer(
        "👋 Здравствуйте, администратор\n"
        "-|• нажми на кнопку для старта •|-",
        reply_markup=kb
    )
    await callback.answer()

# --- НАЧАТЬ ОБЪЯВЛЕНИЕ ---
@dp.callback_query(lambda c: c.data == "start_announce")
async def start_announce(callback: types.CallbackQuery):
    user_states[ADMIN_ID] = "writing_announce"

    await callback.message.answer(
        "📢 Напишите текст чтобы:\n"
        "• отправить пользователям\n"
        "• все будет быстро 💨"
    )
    await callback.answer()

# --- ПОДТВЕРЖДЕНИЕ ---
@dp.message()
async def handle_message(message: types.Message):
    global questions_count

    user_id = message.from_user.id
    text = message.text

    users.add(user_id)

    # --- ОБЪЯВЛЕНИЕ (админ пишет текст) ---
    if user_id == ADMIN_ID and user_states.get(ADMIN_ID) == "writing_announce":
        user_states[ADMIN_ID] = {"confirm": text}

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Да готов", callback_data="yes_send"),
                InlineKeyboardButton(text="❌ Нет назад", callback_data="no_send")
            ]
        ])

        await message.answer(
            f"❓ Вы точно хотите отправить?\n\n{text}",
            reply_markup=kb
        )
        return

    # --- ОТВЕТ АДМИНА ---
    state = user_states.get(user_id)
    if user_id == ADMIN_ID and isinstance(state, dict) and "reply_to" in state:
        target = state["reply_to"]

        await bot.send_message(target, f"📝 Админ ответил\n\n💬 {text}")
        await message.answer("✅ Ответ отправлен")
        user_states[user_id] = "idle"
        return

    # --- ПОЛЬЗОВАТЕЛЬ ---
    if user_id != ADMIN_ID:
        if user_states.get(user_id) != "waiting":
            await message.answer("⚠️ Сначала нажми кнопку «Написать вопрос 📝»")
            return

        questions_count += 1

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Ответить", callback_data=f"reply_{user_id}")]
        ])

        await bot.send_message(
            ADMIN_ID,
            f"📩 Игрок {user_id} отправил вопрос:\n\n{text}",
            reply_markup=kb
        )

        await message.answer("✅ Вопрос отправлен")
        user_states[user_id] = "idle"

# --- ОТМЕНА ---
@dp.callback_query(lambda c: c.data == "no_send")
async def cancel_send(callback: types.CallbackQuery):
    user_states[ADMIN_ID] = "idle"
    await callback.message.answer("↩️ Отмена")
    await callback.answer()

# --- ОТПРАВКА ---
@dp.callback_query(lambda c: c.data == "yes_send")
async def send_announce(callback: types.CallbackQuery):
    data = user_states.get(ADMIN_ID)

    if not isinstance(data, dict):
        return

    text = data["confirm"]

    msg = await callback.message.answer("🕜 Отправляю текст 0%")

    for i in range(1, 101, 10):
        await asyncio.sleep(0.2)
        try:
            await msg.edit_text(f"🕜 Отправляю текст {i}%")
        except:
            pass

    sent = 0
    for user in users:
        try:
            await bot.send_message(user, f"📢 Объявление:\n\n{text}")
            sent += 1
        except:
            pass

    await msg.edit_text(f"📢 Отправлено всем!\n\nОтправлено: {sent}")
    user_states[ADMIN_ID] = "idle"
    await callback.answer()

# --- ОТВЕТИТЬ ---
@dp.callback_query(lambda c: c.data.startswith("reply_"))
async def admin_reply(callback: types.CallbackQuery):
    if callback.from_user.id != ADMIN_ID:
        return

    target = int(callback.data.split("_")[1])
    user_states[ADMIN_ID] = {"reply_to": target}

    await callback.message.answer(f"✏️ Напиши ответ для {target}")
    await callback.answer()

# --- ЗАПУСК ---
async def main():
    await dp.start_polling(bot)

if __name__ == "__main__":
    asyncio.run(main())