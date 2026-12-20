
import logging
from collections import defaultdict
from datetime import datetime

import requests
from flask import current_app

logger = logging.getLogger(__name__)

GEOCODING_URL = "https://api.openweathermap.org/geo/1.0/direct"
CURRENT_WEATHER_URL = "https://api.openweathermap.org/data/2.5/weather"
FORECAST_URL = "https://api.openweathermap.org/data/2.5/forecast"


def get_api_key():
    api_key = current_app.config.get("WEATHER_API_KEY")

    if not api_key:
        raise RuntimeError(
            "WEATHER_API_KEY is missing from your .env file."
        )

    return api_key


def get_coordinates(district, province, latitude=None, longitude=None):
    """Get farmer's coordinates using OpenWeatherMap Geocoding."""

    if latitude is not None and longitude is not None:
        return float(latitude), float(longitude)

    if not district:
        raise ValueError(
            "Your district is missing. Please update your profile."
        )

    api_key = get_api_key()

    location_name = f"{district}, {province or ''}, Pakistan"

    response = requests.get(
        GEOCODING_URL,
        params={
            "q": location_name,
            "limit": 5,
            "appid": api_key,
        },
        timeout=15,
    )

    response.raise_for_status()

    results = response.json()

    for place in results:
        if place.get("country") == "PK":
            return (
                float(place["lat"]),
                float(place["lon"]),
            )

    raise ValueError(
        "District not found. Please check your district and province."
    )


def get_weather(latitude, longitude):
    """Get current weather and five-day forecast."""

    api_key = get_api_key()

    params = {
        "lat": latitude,
        "lon": longitude,
        "appid": api_key,
        "units": "metric",
    }

    # Current weather
    current_response = requests.get(
        CURRENT_WEATHER_URL,
        params=params,
        timeout=20,
    )

    current_response.raise_for_status()
    current_json = current_response.json()

    weather_info = (
        current_json.get("weather") or [{}]
    )[0]

    main = current_json.get("main", {})
    wind = current_json.get("wind", {})
    rain = current_json.get("rain", {})

    current_data = {
        "temperature": main.get("temp"),
        "feels_like": main.get("feels_like"),
        "humidity": main.get("humidity"),
        "rainfall": rain.get("1h", rain.get("3h", 0)),
        "wind_speed": round(
            wind.get("speed", 0) * 3.6, 1
        ),
        "description": weather_info.get(
            "description", "Unavailable"
        ).title(),
        "weather_code": weather_info.get("id"),
        "icon": weather_info.get("icon"),
        "time": current_json.get("dt"),
        "pressure": main.get("pressure"),
    }

    # Five-day forecast, with data every three hours
    forecast_response = requests.get(
        FORECAST_URL,
        params=params,
        timeout=20,
    )

    forecast_response.raise_for_status()
    forecast_json = forecast_response.json()

    entries = forecast_json.get("list", [])

    if not entries:
        raise ValueError(
            "OpenWeatherMap returned an empty forecast."
        )

    daily_data = defaultdict(list)

    for entry in entries:
        date = entry.get("dt_txt", "")[:10]

        if date:
            daily_data[date].append(entry)

    forecast = []

    for date, entries_for_day in daily_data.items():
        temperatures = [
            item["main"]["temp"]
            for item in entries_for_day
            if item.get("main", {}).get("temp") is not None
        ]

        if not temperatures:
            continue

        rainfall = sum(
            item.get("rain", {}).get("3h", 0)
            for item in entries_for_day
        )

        probabilities = [
            item.get("pop", 0) * 100
            for item in entries_for_day
        ]

        first_weather = (
            entries_for_day[0].get("weather") or [{}]
        )[0]

        forecast.append({
            "date": date,
            "description": first_weather.get(
                "description", "Unavailable"
            ).title(),
            "max_temp": max(temperatures),
            "min_temp": min(temperatures),
            "rainfall": round(rainfall, 1),
            "rain_probability": round(
                max(probabilities, default=0)
            ),
            "wind_speed": max(
                item.get("wind", {}).get("speed", 0) * 3.6
                for item in entries_for_day
            ),
        })

    return {
        "current": current_data,
        "forecast": forecast,
        "timezone": forecast_json.get("city", {}).get("timezone"),
        "latitude": forecast_json.get("city", {}).get("coord", {}).get("lat"),
        "longitude": forecast_json.get("city", {}).get("coord", {}).get("lon"),
        "location": forecast_json.get("city", {}).get("name"),
    }


def generate_weather_warnings(weather):
    """Generate basic weather advisories."""

    current = weather["current"]
    warnings = []

    temperature = current.get("temperature")
    rainfall = current.get("rainfall")
    wind = current.get("wind_speed")

    if temperature is not None and temperature >= 40:
        warnings.append({
            "severity": "high",
            "title_en": "Extreme heat advisory",
            "title_ur": "شدید گرمی کی اطلاع",
            "message_en": (
                "Very high temperatures are present. Check crop moisture "
                "and local irrigation guidance. Avoid unnecessary field "
                "work during the hottest hours."
            ),
            "message_ur": (
                "درجہ حرارت بہت زیادہ ہے۔ فصل میں نمی اور مقامی آبپاشی "
                "کی ہدایات چیک کریں۔ شدید گرمی میں غیر ضروری کھیت کا کام "
                "نہ کریں۔"
            ),
        })

    if rainfall is not None and rainfall >= 20:
        warnings.append({
            "severity": "medium",
            "title_en": "Heavy rainfall advisory",
            "title_ur": "زیادہ بارش کی اطلاع",
            "message_en": (
                "Rainfall is currently high. Check field drainage "
                "and avoid applying fertilizer or pesticides immediately "
                "before heavy rain."
            ),
            "message_ur": (
                "بارش زیادہ ہو رہی ہے۔ کھیت میں پانی کے نکاس کا جائزہ "
                "لیں اور شدید بارش سے پہلے کھاد یا زرعی زہر استعمال نہ کریں۔"
            ),
        })

    if wind is not None and wind >= 40:
        warnings.append({
            "severity": "medium",
            "title_en": "Strong wind advisory",
            "title_ur": "تیز ہوا کی اطلاع",
            "message_en": (
                "Strong winds may affect spraying. Avoid pesticide "
                "spraying in unsuitable wind conditions and follow "
                "the product label."
            ),
            "message_ur": (
                "تیز ہوا اسپرے کو متاثر کر سکتی ہے۔ نامناسب ہوا میں "
                "زرعی اسپرے نہ کریں اور دوا کے لیبل کی ہدایات پر عمل کریں۔"
            ),
        })

    for day in weather.get("forecast", []):
        if day.get("rainfall", 0) >= 30:
            warnings.append({
                "severity": "medium",
                "title_en": "Rain expected in the forecast",
                "title_ur": "موسم میں بارش کا امکان",
                "message_en": (
                    f"Forecast rainfall on {day['date']} is "
                    f"{day['rainfall']} mm. Check drainage and plan "
                    "field activities accordingly."
                ),
                "message_ur": (
                    f"{day['date']} کو تقریباً {day['rainfall']} "
                    "ملی میٹر بارش کی پیش گوئی ہے۔ کھیت کے نکاس "
                    "اور زرعی کاموں کی منصوبہ بندی کریں۔"
                ),
            })

    return warnings
