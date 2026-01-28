from aiogram import Router, types, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import StatesGroup, State

from src.storage import users
from src.services.water_norm_calc import water_norm_calc
from src.services.water_norm_calc import get_weather
from src.services.calories_norm_calc import calories_norm_calc
from src.services.get_food_calc import get_kcal_per_100g

router = Router()


kb_start = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Заполнить профиль")]
    ],
    resize_keyboard=True
)

kb_main = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Профиль"), types.KeyboardButton(text="Прогресс")],
        [types.KeyboardButton(text="Вода"), types.KeyboardButton(text="Еда")],
        [types.KeyboardButton(text="Тренировка")],
    ],
    resize_keyboard=True
)

kb_amount = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Введите количество")],
        [types.KeyboardButton(text="Назад")],
    ],
    resize_keyboard=True
)

kb_workout_type = types.ReplyKeyboardMarkup(
    keyboard=[
        [types.KeyboardButton(text="Бег"), types.KeyboardButton(text="Приседания")],
        [types.KeyboardButton(text="Отжимания"), types.KeyboardButton(text="Подтягивания")],
        [types.KeyboardButton(text="Назад")],
    ],
    resize_keyboard=True
)


class ProfileForm(StatesGroup):
    weight = State()
    height = State()
    age = State()
    activity = State()
    city = State()


class UiFlow(StatesGroup):
    water_amount = State()
    food_name = State()
    food_grams = State()
    workout_type = State()
    workout_minutes = State()


@router.message(Command("start"))
async def cmd_start(message: types.Message):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_start)
    else:
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_main)


@router.message(F.text == "Заполнить профиль")
async def ui_set_profile(message: types.Message, state: FSMContext):
    await cmd_profile(message, state)


@router.message(F.text == "Профиль")
async def ui_show_profile(message: types.Message):
    await cmd_show_profile(message)


@router.message(F.text == "Прогресс")
async def ui_check_progress(message: types.Message):
    await cmd_show_progress(message)


@router.message(F.text == "Назад")
async def ui_back(message: types.Message, state: FSMContext):
    await state.clear()
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
    else:
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_main)


@router.message(F.text == "Вода")
async def ui_water(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        return
    await state.clear()
    await state.set_state(UiFlow.water_amount)
    await message.answer("Введите количество (мл)", reply_markup=kb_amount)


@router.message(UiFlow.water_amount, F.text == "Введите количество")
async def ui_water_enter_amount(message: types.Message):
    await message.answer("Введите количество (мл)", reply_markup=types.ReplyKeyboardRemove())


@router.message(UiFlow.water_amount)
async def ui_log_water_amount(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        await state.clear()
        return

    u = users[user_id]

    try:
        drunk_water = int(message.text.strip())
        if drunk_water <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Использование: /log_water <мл>\nНапример: /log_water 250")
        return

    u['logged_water'] += drunk_water
    remaining_water = u['water_goal'] - u['logged_water']

    await state.clear()

    if remaining_water <= 0:
        await message.answer(
            "Отлично, комрад! Тебе удалось выпить все запланированное количество воды!",
            reply_markup=kb_main
        )
    else:
        await message.answer(
            "Отлично, комрад! Тебе осталось:\n\n"
            f"{remaining_water}\n",
            reply_markup=kb_main
        )


@router.message(F.text == "Еда")
async def ui_food(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        return
    await state.clear()
    await state.set_state(UiFlow.food_name)
    await message.answer("Что за продукт?", reply_markup=types.ReplyKeyboardRemove())


@router.message(UiFlow.food_name)
async def ui_food_name(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        await state.clear()
        return

    food = message.text.strip()
    result = await get_kcal_per_100g(food)

    if not result:
        await message.answer("Комрад, я не нашел ккал ;()")
        await state.clear()
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_main)
        return

    name, kcal_100g = result
    if (kcal_100g is None) or (name is None):
        await message.answer("Комрад, я не нашел ккал ;()")
        await state.clear()
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_main)
        return

    await state.update_data(kcal_100g=float(kcal_100g), food_query=food)
    await state.set_state(UiFlow.food_grams)

    await message.answer(
        f"Найс! {food} — {round(kcal_100g, 2)} ккал на 100г.\nСколько граммов ты съел?",
        reply_markup=kb_amount
    )


@router.message(UiFlow.food_grams, F.text == "Введите количество")
async def ui_food_enter_grams(message: types.Message):
    await message.answer("Введите количество (гр)", reply_markup=types.ReplyKeyboardRemove())


@router.message(UiFlow.food_grams)
async def ui_food_grams(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        await state.clear()
        return

    u = users[user_id]
    data = await state.get_data()

    try:
        grams = int(message.text.strip())
        if grams <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Введи число граммов, например: 150")
        return

    kcal = float(data["kcal_100g"]) * grams / 100.0
    u["logged_calories"] += kcal
    remaining = u["calories_goal"] - u["logged_calories"]

    await state.clear()

    await message.answer(f"Вау, это целых {round(kcal, 2)} ккал!")

    if remaining <= 0:
        await message.answer(
            "Отлично, комрад! Тебе удалось добрать все запланированное количество ккал!",
            reply_markup=kb_main
        )
    else:
        await message.answer(
            "Отлично, комрад! Тебе осталось добрать:\n\n"
            f"{round(remaining, 2)} ккал\n",
            reply_markup=kb_main
        )


@router.message(F.text == "Тренировка")
async def ui_workout(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        return
    await state.clear()
    await state.set_state(UiFlow.workout_type)
    await message.answer("Какой вид тренировки?", reply_markup=kb_workout_type)


@router.message(UiFlow.workout_type)
async def ui_workout_type_pick(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        await state.clear()
        return

    t = (message.text or "").strip().lower()
    mapping = {
        "бег": "бег",
        "отжимания": "отжимания",
        "приседания": "приседания",
        "подтягивания": "подтягивания",
    }

    workout_type = mapping.get(t)
    if not workout_type:
        await message.answer("Не знаю такой тип тренировки \nЗнаю: бег, приседания, отжимания, подтягивания")
        return

    await state.update_data(workout_type=workout_type)
    await state.set_state(UiFlow.workout_minutes)
    await message.answer("Введите количество (мин)", reply_markup=kb_amount)


@router.message(UiFlow.workout_minutes, F.text == "Введите количество")
async def ui_workout_enter_minutes(message: types.Message):
    await message.answer("Введите количество (мин)", reply_markup=types.ReplyKeyboardRemove())


@router.message(UiFlow.workout_minutes)
async def ui_workout_minutes(message: types.Message, state: FSMContext):
    user_id = str(message.from_user.id)
    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile", reply_markup=kb_start)
        await state.clear()
        return

    u = users[user_id]
    data = await state.get_data()

    try:
        workout_time = int(message.text.strip())
        if workout_time <= 0:
            raise ValueError
    except ValueError:
        await message.answer("Использование: /log_workout <тип тренировки> <затраченное время (минуты)>")
        await message.answer("Например: /log_workout бег 25\nПоддерживаемые варианты: бег, приседания, отжимания, подтягивания")
        return

    workout_type = data.get("workout_type")

    if workout_type == 'бег':
        burned_now = 13 * workout_time
    elif workout_type == 'приседания':
        burned_now = 8 * workout_time
    elif workout_type == 'отжимания':
        burned_now = 10 * workout_time
    elif workout_type == 'подтягивания':
        burned_now = 13 * workout_time
    else:
        await message.answer("Не знаю такой тип тренировки \nЗнаю: бег, приседания, отжимания, подтягивания")
        await state.clear()
        await message.answer("Доброго времени суток, комрад! Ну что, потренируемся?", reply_markup=kb_main)
        return

    u['burned_calories'] += burned_now

    additional_water = 200 * (workout_time // 30)
    remaining_calories = u['calories_goal'] - u['burned_calories']

    await state.clear()

    await message.answer(
        f"Отлично, комрад! {workout_type} в течение {workout_time} минут - {burned_now} ккал сожжено!"
    )

    if (workout_time // 30) > 0:
        u['water_goal'] += additional_water
        await message.answer(f"Дополнительно выпей теперь {additional_water} мл")

    if remaining_calories <= 0:
        await message.answer(
            "Отлично, комрад! Тебе удалось сжечь все запланированное количество ккал!",
            reply_markup=kb_main
        )
    else:
        await message.answer(
            "Тебе осталось сжечь:\n\n"
            f"{remaining_calories} ккал \n",
            reply_markup=kb_main
        )


@router.message(Command("set_profile"))
async def cmd_profile(message: types.Message, state: FSMContext):
    await state.clear()
    await message.answer("Введите ваш вес (в кг):", reply_markup=types.ReplyKeyboardRemove())
    await state.set_state(ProfileForm.weight)


@router.message(ProfileForm.weight)
async def process_weight(message: types.Message, state: FSMContext):
    text = message.text.strip()

    try:
        weight = float(text)
        if weight <= 0 or weight > 500:
            raise ValueError
    except ValueError:
        await message.answer("Введите вес числом (например: 80).")
        return

    await state.update_data(weight=weight)
    await message.answer("Введите ваш рост (в см):")
    await state.set_state(ProfileForm.height)


@router.message(ProfileForm.height)
async def process_height(message: types.Message, state: FSMContext):
    text = message.text.strip()

    try:
        height = int(text)
        if height < 50 or height > 260:
            raise ValueError
    except ValueError:
        await message.answer("Введите рост целым числом (например: 184).")
        return

    await state.update_data(height=height)
    await message.answer("Введите ваш возраст:")
    await state.set_state(ProfileForm.age)


@router.message(ProfileForm.age)
async def process_age(message: types.Message, state: FSMContext):
    text = message.text.strip()

    try:
        age = int(text)
        if age < 5 or age > 120:
            raise ValueError
    except ValueError:
        await message.answer("Введите возраст целым числом (например: 26).")
        return

    await state.update_data(age=age)
    await message.answer("Сколько минут активности у вас в день?")
    await state.set_state(ProfileForm.activity)


@router.message(ProfileForm.activity)
async def process_activity(message: types.Message, state: FSMContext):
    text = message.text.strip()

    try:
        activity = int(text)
        if activity < 0 or activity > 1000:
            raise ValueError
    except ValueError:
        await message.answer("Введите активность числом в минутах (например: 45).")
        return

    await state.update_data(activity=activity)
    await message.answer("В каком городе вы находитесь?")
    await state.set_state(ProfileForm.city)


@router.message(ProfileForm.city)
async def process_city(message: types.Message, state: FSMContext):
    city = message.text.strip()

    if not city:
        await message.answer("Введите город текстом (например: Moscow).")
        return

    await state.update_data(city=city)

    data = await state.get_data()
    user_id = str(message.from_user.id)

    temp = await get_weather(city)

    water_norm = water_norm_calc(temp, data['weight'], data['activity'])
    calories_norm = calories_norm_calc(data['height'], data['weight'], data['activity'], data['age'])

    users[user_id] = {
        "weight": data["weight"],
        "height": data["height"],
        "age": data["age"],
        "activity": data["activity"],
        "city": data["city"],
        "water_goal": water_norm,
        "calories_goal": calories_norm,
        "logged_water": 0,
        "logged_calories": 0,
        "burned_calories": 0,
    }

    await message.answer(
        "Отлично, комрад! Твой профиль сохранён!\n\n"
        "Проверить можешь командой: \n/show_profile\n\n"
        f"Твоя норма воды в день: {users[user_id]['water_goal']}\n"
        f"Твоя норма ккал в день: {users[user_id]['calories_goal']}",
        reply_markup=kb_main
    )

    await state.clear()


@router.message(Command("show_profile"))
async def cmd_show_profile(message: types.Message):
    user_id = str(message.from_user.id)

    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile")
        return

    u = users[user_id]
    await message.answer(
        f"Вес: {u['weight']}\n"
        f"Рост: {u['height']}\n"
        f"Возраст: {u['age']}\n"
        f"Активность: {u['activity']}\n"
        f"Город: {u['city']}\n"
        f"Цель по воде: {u['water_goal']}\n"
        f"Цель по ккал: {u['calories_goal']}\n"
    )


@router.message(Command("check_progress"))
async def cmd_show_progress(message: types.Message):
    user_id = str(message.from_user.id)

    if user_id not in users:
        await message.answer("Профиль не найден. Заполни его через /set_profile")
        return

    u = users[user_id]

    await message.answer(
        "Комрад, твой прогресс:\n\n"
        f" - Выпито {u['logged_water']} мл воды\n"
        f" - Осталось {max(0, round(u['water_goal'] - u['logged_water'], 2))} мл\n\n"
        f" - Потреблено {u['logged_calories']} из {u['calories_goal']} ккал\n"
        f" - Сожжено {u['burned_calories']} ккал\n"
        f" - Баланс {max(0, round(u['calories_goal'] - u['logged_calories'] - u['burned_calories'], 2))} ккал\n"
    )
