import psycopg2, asyncio
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton, CallbackQuery
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.context import FSMContext

conn = psycopg2.connect(
    host="localhost",
    database="bot",
    port=5432,
    user="postgres",
    password="02032004"
)
cur = conn.cursor()

bot = Bot(token='8448610801:AAHX-_jgWEjzrAo9ebcn3HwQvKGbvW-ynYk')
dp = Dispatcher()

cur.execute("""
create table if not exists users (
    id serial primary key,
    telegram_id bigint unique not null,
    username varchar(50) unique not null,
    is_admin boolean default false,
    created_at date not null default now()
)
""")
cur.execute("""
create table if not exists dishs (
    id serial primary key,
    name varchar(100) not null,
    description text not null,
    price numeric not null,
    image text,
    created_at date not null default now()
)
""")
cur.execute("""
create table if not exists carts (
    id serial primary key,
    user_id int references users(id),
    dish_id int references dishs(id),
    quantity int not null check(quantity>0),
    created_at date not null default now()
)
""")
conn.commit()

add_dish_btn = KeyboardButton(text="Илова кардани продукт")
view_dishes_btn = KeyboardButton(text="Намоиши продукт")
keys_admin = ReplyKeyboardMarkup(keyboard=[[add_dish_btn, view_dishes_btn]], resize_keyboard=True)

def knopka_admin(pid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Нав кардани продукт", callback_data=f"update_{pid}")],
        [InlineKeyboardButton(text="Удалит кардани продукт", callback_data=f"delete_{pid}")]
    ])

view_dishes_user_btn = KeyboardButton(text="Намоиши продукт")
view_cart_btn = KeyboardButton(text="Намоиши корзина")
keys_user = ReplyKeyboardMarkup(keyboard=[[view_dishes_user_btn, view_cart_btn]], resize_keyboard=True)

def knopka_cart(pid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Удалит аз корзина", callback_data=f"del_cart_{pid}")]
    ])

def knopka_user(pid):
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Илова ба корзина", callback_data=f"add_cart_{pid}")]
    ])

class Taom(StatesGroup):
    nom = State()
    tavsif = State()
    narx = State()
    surat = State()

class Korzina(StatesGroup):
    miqdor = State()

@dp.message(Command("myid"))
async def namoi_id(message: types.Message):
    await message.answer(f"ID-и Telegram-и шумо: {message.from_user.id}")

@dp.message(Command("start"))
async def robaro_oqo(message: types.Message):
    telegram_id = message.from_user.id
    username = message.from_user.username or "User"
    cur.execute("select id, is_admin from users where telegram_id = %s", (telegram_id,))
    user = cur.fetchone()
    if not user:
        cur.execute("insert into users(telegram_id, username) values (%s, %s)", (telegram_id, username))
        conn.commit()
        is_admin = False
    else:
        is_admin = user[1]
    keyboard = keys_admin if is_admin else keys_user
    role_text = "Шумо админ ҳастед" if is_admin else "Шумо истифодабаранда ҳастед"
    await message.answer(f"Салом, {username}! {role_text}", reply_markup=keyboard)

@dp.message(lambda m: m.text == "Илова кардани продукт")
async def shuru_ichav_dish(message: types.Message, state: FSMContext):
    await message.answer("Номи продуктро ворид кунед:")
    await state.set_state(Taom.nom)

@dp.message(Taom.nom)
async def ichav_nom(message: types.Message, state: FSMContext):
    await state.update_data(nom=message.text)
    await message.answer("Маълумоти продуктро ворид кунед:")
    await state.set_state(Taom.tavsif)

@dp.message(Taom.tavsif)
async def ichav_tavsif(message: types.Message, state: FSMContext):
    await state.update_data(tavsif=message.text)
    await message.answer("Нархи продуктро ворид кунед:")
    await state.set_state(Taom.narx)

@dp.message(Taom.narx)
async def ichav_narx(message: types.Message, state: FSMContext):
    await state.update_data(narx=float(message.text))
    await message.answer("Агар мехоҳед, суроғаи расмро фиристед (ё 'не'):")
    await state.set_state(Taom.surat)

@dp.message(Taom.surat)
async def ichav_surat(message: types.Message, state: FSMContext):
    data = await state.get_data()
    image = None if message.text.lower() == 'не' else message.text
    if 'pid' in data:
        cur.execute("update dishs set name=%s, description=%s, price=%s, image=%s where id=%s",
                    (data['nom'], data['tavsif'], data['narx'], image, data['pid']))
        await message.answer("продукт  нав шуд!")
    else:
        cur.execute("insert into dishs(name, description, price, image) values (%s, %s, %s, %s)",
                    (data['nom'], data['tavsif'], data['narx'], image))
        await message.answer("продукт  илова шуд!")
    conn.commit()
    await state.clear()

@dp.message(lambda m: m.text == "Намоиши продукт")
async def namoi_dish(message: types.Message):
    telegram_id = message.from_user.id
    cur.execute("select is_admin from users where telegram_id = %s", (telegram_id,))
    is_admin = cur.fetchone()[0]
    cur.execute("select id, name, description, price, created_at from dishs")
    dishes = cur.fetchall()
    if not dishes:
        await message.answer("Ҳеҷ продукте вуҷуд надорад.")
        return
    for dish in dishes:
        pid, name, desc, price, date = dish
        text = f"Ном: {name}\nТавсиф: {desc}\nНарх: {price}\nСана: {date}"
        await message.answer(text, reply_markup=knopka_admin(pid) if is_admin else knopka_user(pid))

@dp.message(lambda m: m.text == "Намоиши корзина")
async def namoi_korzina(message: types.Message):
    cur.execute("select id from users where telegram_id = %s", (message.from_user.id,))
    user_id = cur.fetchone()[0]
    cur.execute("select c.id, d.name, d.price, c.quantity, d.created_at, d.description from carts c join dishs d on c.dish_id = d.id where c.user_id = %s", (user_id,))
    items = cur.fetchall()
    if not items:
        await message.answer("Корзина хол аст.")
        return
    for c_id, name, price, qty, date, desc in items:
        await message.answer(f"ID: {c_id}\nНом: {name}\nТавсиф: {desc}\nМиқдор: {qty}\nНарх: {price}\nСана: {date}", reply_markup=knopka_cart(c_id))

@dp.callback_query(F.data.startswith("delete_"))
async def hazf_dish(callback: CallbackQuery):
    pid = int(callback.data.split("_")[1])
    cur.execute("delete from carts where dish_id = %s", (pid,))
    cur.execute("delete from dishs where id = %s", (pid,))
    conn.commit()
    await callback.message.answer("продукт  Удалит шуд!")
    await callback.answer()

@dp.callback_query(F.data.startswith("update_"))
async def navsozi_dish(callback: CallbackQuery, state: FSMContext):
    pid = int(callback.data.split("_")[1])
    await state.update_data(pid=pid)
    await callback.message.answer("Номи нави продуктро ворид кунед:")
    await state.set_state(Taom.nom)
    await callback.answer()

@dp.callback_query(F.data.startswith("del_cart_"))
async def hazf_cart(callback: CallbackQuery):
    pid = int(callback.data.replace("del_cart_", ""))
    cur.execute("delete from carts where id = %s", (pid,))
    conn.commit()
    await callback.message.answer("продукт аз корзина Удалит шуд")
    await callback.answer()

@dp.callback_query(F.data.startswith("add_cart_"))
async def ilova_cart(callback: CallbackQuery):
    pid = int(callback.data.replace("add_cart_", ""))
    telegram_id = callback.from_user.id
    cur.execute("select id from users where telegram_id = %s", (telegram_id,))
    user_id = cur.fetchone()[0]
    cur.execute("select id, quantity from carts where user_id = %s and dish_id = %s", (user_id, pid))
    existing = cur.fetchone()
    if existing:
        cur.execute("update carts set quantity = quantity + 1 where id = %s", (existing[0],))
    else:
        cur.execute("insert into carts(user_id, dish_id, quantity) values (%s, %s, 1)", (user_id, pid))
    conn.commit()
    await callback.message.answer("продукт ба корзина  илова шуд!")
    await callback.answer()

if __name__ == "__main__":
    asyncio.run(dp.start_polling(bot))
