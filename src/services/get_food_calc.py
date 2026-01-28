import aiohttp
import os
from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

# Берём токен из переменных окружения
RAPIDAPI_KEY = os.getenv("RAPIDAPI_KEY")

RAPIDAPI_HOST = "edamam-food-and-grocery-database.p.rapidapi.com"


# функция перевода написана с помощью ChatGPT
_translate_cache = {}

async def ru_to_en(text: str) -> str:
    t = (text or "").strip()
    if not t:
        return t
    if t in _translate_cache:
        return _translate_cache[t]

    url = "https://api.mymemory.translated.net/get"
    params = {"q": t, "langpair": "ru|en"}

    async with aiohttp.ClientSession() as s:
        async with s.get(url, params=params, timeout=10) as r:
            data = await r.json()

    en = (data.get("responseData") or {}).get("translatedText") or t
    _translate_cache[t] = en
    return en

async def get_kcal_per_100g(product_name: str):
    query = await ru_to_en(product_name)

    url = f"https://{RAPIDAPI_HOST}/api/food-database/v2/parser"
    params = {"ingr": query, "nutrition-type": "cooking"}
    headers = {"X-RapidAPI-Key": RAPIDAPI_KEY, "X-RapidAPI-Host": RAPIDAPI_HOST}

    async with aiohttp.ClientSession(headers=headers) as session:
        async with session.get(url, params=params, timeout=10) as resp:
            if resp.status != 200:
                return None
            data = await resp.json()

    candidates = (data.get("parsed") or []) + (data.get("hints") or [])
    for item in candidates:
        food = item.get("food") or {}
        nutrients = food.get("nutrients") or {}
        kcal_100g = nutrients.get("ENERC_KCAL")
        if kcal_100g is not None:
            name = food.get("label") or product_name
            return name, kcal_100g

    return None
