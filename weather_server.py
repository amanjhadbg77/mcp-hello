"""
Weather MCP server (stdio).

Uses Open-Meteo (free, no API key): https://open-meteo.com/

Run:
  pip install -e .
  python weather_server.py

Add to Cursor MCP settings (stdio), same as server.py but point args at this file.
"""

from __future__ import annotations

import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import urlopen

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Weather")

_GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
_FORECAST_URL = "https://api.open-meteo.com/v1/forecast"

_WMO_DESCRIPTIONS: dict[int, str] = {
    0: "Clear sky",
    1: "Mainly clear",
    2: "Partly cloudy",
    3: "Overcast",
    45: "Fog",
    48: "Depositing rime fog",
    51: "Light drizzle",
    53: "Moderate drizzle",
    55: "Dense drizzle",
    61: "Slight rain",
    63: "Moderate rain",
    65: "Heavy rain",
    71: "Slight snow",
    73: "Moderate snow",
    75: "Heavy snow",
    80: "Slight rain showers",
    81: "Moderate rain showers",
    82: "Violent rain showers",
    95: "Thunderstorm",
    96: "Thunderstorm with slight hail",
    99: "Thunderstorm with heavy hail",
}


def _http_get_json(url: str) -> dict:
    with urlopen(url, timeout=15) as response:
        return json.loads(response.read().decode())


def _weather_code_label(code: int) -> str:
    if code in _WMO_DESCRIPTIONS:
        return _WMO_DESCRIPTIONS[code]
    if 56 <= code <= 57:
        return "Freezing drizzle"
    if 66 <= code <= 67:
        return "Freezing rain"
    if code == 77:
        return "Snow grains"
    if 85 <= code <= 86:
        return "Snow showers"
    return f"Conditions (code {code})"


def fetch_weather(city: str = "London") -> str:
    """Resolve city name and return a short current-weather summary."""
    city = city.strip()
    if not city:
        return "Error: city name is empty."

    try:
        geo_url = (
            f"{_GEOCODE_URL}?name={quote(city)}&count=1"
            "&language=en&format=json"
        )
        geo = _http_get_json(geo_url)
        results = geo.get("results") or []
        if not results:
            return f"No location found for '{city}'. Try a larger nearby city."

        place = results[0]
        lat = place["latitude"]
        lon = place["longitude"]
        label = place.get("name", city)
        admin = place.get("admin1")
        country = place.get("country_code", "")
        location = f"{label}, {admin}, {country}" if admin else f"{label}, {country}"

        forecast_url = (
            f"{_FORECAST_URL}?latitude={lat}&longitude={lon}"
            "&current=temperature_2m,relative_humidity_2m,apparent_temperature,"
            "precipitation,weather_code,wind_speed_10m"
            "&wind_speed_unit=kmh&timezone=auto"
        )
        forecast = _http_get_json(forecast_url)
        current = forecast.get("current") or {}

        temp = current.get("temperature_2m")
        feels = current.get("apparent_temperature")
        humidity = current.get("relative_humidity_2m")
        precip = current.get("precipitation", 0)
        wind = current.get("wind_speed_10m")
        code = int(current.get("weather_code", -1))
        conditions = _weather_code_label(code)

        lines = [
            f"Location: {location}",
            f"Conditions: {conditions}",
            f"Temperature: {temp}°C (feels like {feels}°C)",
            f"Humidity: {humidity}%",
            f"Wind: {wind} km/h",
            f"Precipitation (current hour): {precip} mm",
        ]
        return "\n".join(lines)

    except HTTPError as exc:
        return f"Weather service error: HTTP {exc.code}"
    except URLError as exc:
        return f"Weather service unreachable: {exc.reason}"
    except (KeyError, TypeError, ValueError) as exc:
        return f"Could not parse weather data: {exc}"


@mcp.tool()
def get_weather(city: str = "London") -> str:
    """Return current weather for a city using Open-Meteo."""
    return fetch_weather(city)


@mcp.resource("weather://current/{city}")
def weather_resource(city: str = "London") -> str:
    """Read-only current weather snapshot for the model context."""
    return fetch_weather(city)


@mcp.prompt()
def clothing_prompt(city: str = "London") -> str:
    """Suggest practical outdoor clothing based on live weather for a city."""
    report = fetch_weather(city)
    return (
        f"You are a practical stylist helping someone dress for the weather.\n\n"
        f"Weather report for {city}:\n{report}\n\n"
        "Recommend specific clothing and accessories for going outside today. "
        "Consider temperature, wind, rain or snow, and humidity. "
        "Use a short bulleted list and one closing sentence explaining your main choice."
    )


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    main()
