import aiohttp
import os
from dotenv import load_dotenv

# Загружаем переменные из .env
load_dotenv()

# Берём токен из переменных окружения
API_KEY= os.getenv("OPENWEATHERMAP_API_KEY")

if not API_KEY:
    raise ValueError("OPENWEATHERMAP_API_KEY не найден. Проверь файл .env и переменную ключа API")

async def get_weather(city: str):
    url = "https://api.openweathermap.org/data/2.5/weather"
    params = {"q": city, "appid": API_KEY, "units": "metric", "lang": "ru"}

    try:
        async with aiohttp.ClientSession() as session:
            async with session.get(url, params=params, timeout=10) as resp:
                if resp.status != 200:
                    return None
                data = await resp.json()
                return float(data["main"]["temp"])
    except Exception:
        return None


def water_norm_calc(temp: float, weight: float, activity: int):
    if temp > 25.0:
        water_norm = int(weight * 30 + (activity / 30) * 500 + 1000)
        
    else:
        water_norm = int(weight * 30 + (activity / 30) * 500)

    return water_norm
