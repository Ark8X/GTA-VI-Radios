import json
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
SETTINGS_PATH = os.path.join(BASE_DIR, "settings.json")
STATIONS_PATH = os.path.join(BASE_DIR, "stations.json")

DEFAULT_SETTINGS = {
    "activation_key": "f13",
    "auto_play": True,
    "restore_focus": True,
}


def load_settings() -> dict:
    if not os.path.exists(SETTINGS_PATH):
        save_settings(DEFAULT_SETTINGS)
        return dict(DEFAULT_SETTINGS)
    with open(SETTINGS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    for k, v in DEFAULT_SETTINGS.items():
        data.setdefault(k, v)
    return data


def save_settings(settings: dict) -> None:
    with open(SETTINGS_PATH, "w", encoding="utf-8") as f:
        json.dump(settings, f, indent=2, ensure_ascii=False)


def load_stations() -> list[dict]:
    if not os.path.exists(STATIONS_PATH):
        return []
    with open(STATIONS_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)
    return data.get("stations", [])


def save_stations(stations: list[dict]) -> None:
    with open(STATIONS_PATH, "w", encoding="utf-8") as f:
        json.dump({"stations": stations}, f, indent=2, ensure_ascii=False)
