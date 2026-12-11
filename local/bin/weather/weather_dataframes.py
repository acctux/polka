import json
from pathlib import Path

import openmeteo_requests
import pandas as pd
import requests_cache
from retry_requests import retry

COORD_FILE: Path = Path.home() / ".local" / "bin" / "weather" / "coordinates.json"


def fetch_weather_response(coordinate_file: Path):
    cache_session = requests_cache.CachedSession(".cache", expire_after=900)
    retry_session = retry(cache_session, retries=5, backoff_factor=0.2)
    client = openmeteo_requests.Client(session=retry_session)

    with open(coordinate_file, "r") as f:
        conf = json.load(f)

    lat = conf["latitude"]
    lon = conf["longitude"]
    timezone = conf["timezone"]

    params = {
        "latitude": lat,
        "longitude": lon,
        "daily": [
            "weather_code",
            "temperature_2m_max",
            "temperature_2m_min",
            "sunrise",
            "sunset",
            "precipitation_sum",
            "precipitation_probability_max",
        ],
        "hourly": [
            "temperature_2m",
            "dew_point_2m",
            "relative_humidity_2m",
            "precipitation_probability",
            "precipitation",
            "weather_code",
            "cloud_cover",
            "wind_speed_10m",
            "wind_direction_10m",
            "soil_temperature_0cm",
            "soil_moisture_3_to_9cm",
            "soil_moisture_9_to_27cm",
            "is_day",
        ],
        "past_days": 3,
        "timezone": timezone,
        "forecast_days": 14,
    }
    url = "https://api.open-meteo.com/v1/forecast"
    return client.weather_api(url, params=params)[0]


def build_hourly_dataframe(response) -> pd.DataFrame:
    hourly = response.Hourly()
    hourly_data = {
        "date": pd.date_range(
            start=pd.to_datetime(hourly.Time(), unit="s", utc=True),
            end=pd.to_datetime(hourly.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=hourly.Interval()),
            inclusive="left",
        ).tz_convert(response.Timezone().decode())
    }
    hourly_data["temperature_2m"] = hourly.Variables(0).ValuesAsNumpy()
    hourly_data["dew_point_2m"] = hourly.Variables(1).ValuesAsNumpy()
    hourly_data["relative_humidity_2m"] = hourly.Variables(2).ValuesAsNumpy()
    hourly_data["precipitation_probability"] = hourly.Variables(3).ValuesAsNumpy()
    hourly_data["precipitation"] = hourly.Variables(4).ValuesAsNumpy()
    hourly_data["weather_code"] = hourly.Variables(5).ValuesAsNumpy()
    hourly_data["cloud_cover"] = hourly.Variables(6).ValuesAsNumpy()
    hourly_data["wind_speed_10m"] = hourly.Variables(7).ValuesAsNumpy()
    hourly_data["wind_direction_10m"] = hourly.Variables(8).ValuesAsNumpy()
    hourly_data["soil_temperature_0cm"] = hourly.Variables(9).ValuesAsNumpy()
    hourly_data["soil_moisture_3_to_9cm"] = hourly.Variables(10).ValuesAsNumpy()
    hourly_data["soil_moisture_9_to_27cm"] = hourly.Variables(11).ValuesAsNumpy()
    hourly_data["is_day"] = hourly.Variables(12).ValuesAsNumpy()
    return pd.DataFrame(hourly_data)


def build_daily_dataframe(response) -> pd.DataFrame:
    daily = response.Daily()
    daily_data = {
        "date": pd.date_range(
            start=pd.to_datetime(daily.Time(), unit="s", utc=True),
            end=pd.to_datetime(daily.TimeEnd(), unit="s", utc=True),
            freq=pd.Timedelta(seconds=daily.Interval()),
            inclusive="left",
        ).tz_convert(response.Timezone().decode())
    }
    daily_data["weather_code"] = daily.Variables(0).ValuesAsNumpy()
    daily_data["temperature_2m_max"] = daily.Variables(1).ValuesAsNumpy()
    daily_data["temperature_2m_min"] = daily.Variables(2).ValuesAsNumpy()
    daily_data["sunrise"] = pd.to_datetime(
        daily.Variables(3).ValuesInt64AsNumpy(),
        unit="s",
        utc=True,
    ).tz_convert(response.Timezone().decode())
    daily_data["sunset"] = pd.to_datetime(
        daily.Variables(4).ValuesInt64AsNumpy(),
        unit="s",
        utc=True,
    ).tz_convert(response.Timezone().decode())
    daily_data["precipitation_sum"] = daily.Variables(5).ValuesAsNumpy()
    daily_data["precipitation_probability_max"] = daily.Variables(6).ValuesAsNumpy()
    return pd.DataFrame(daily_data)


def load_weather_dataframes():
    response = fetch_weather_response(coordinate_file=COORD_FILE)
    hourly_df = build_hourly_dataframe(response)
    daily_df = build_daily_dataframe(response)
    return hourly_df, daily_df
