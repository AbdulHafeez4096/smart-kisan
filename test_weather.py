from dotenv import load_dotenv
import os
import requests

load_dotenv()

api_key = os.getenv("WEATHER_API_KEY")

if not api_key:
    print("ERROR: WEATHER_API_KEY is missing")
    raise SystemExit(1)

url = "https://api.openweathermap.org/data/2.5/weather"

params = {
    "lat": 33.5651,
    "lon": 73.0169,
    "appid": api_key,
    "units": "metric",
}

try:
    response = requests.get(
        url,
        params=params,
        timeout=20
    )

    response.raise_for_status()

    data = response.json()

    print("OPENWEATHERMAP WORKING!")
    print("Location:", data.get("name"))
    print("Temperature:", data["main"]["temp"], "°C")
    print("Humidity:", data["main"]["humidity"], "%")
    print("Weather:", data["weather"][0]["description"])

except requests.exceptions.HTTPError as error:
    print("API ERROR:", error)
    print("Response:", response.text)

except Exception as error:
    print("CONNECTION ERROR:", type(error).__name__, error)