"""
Dwell Café Uppsala — Daily Menu Switcher
Runs daily at 06:00 Swedish time (Europe/Stockholm) via the Dwell Café Daily Menu Agent.
Updates data/active-menu.json to the current weekday's menu (Mon–Fri), Saturday À la Carte, or Sunday Closed.
"""
import datetime
import json
import os
import sys
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MENUS_PATH = os.path.join(BASE_DIR, "data", "menus.json")
ACTIVE_PATH = os.path.join(BASE_DIR, "data", "active-menu.json")

WEEKDAY_KEYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]
SV_DAYS = {
    "monday": "Måndag",
    "tuesday": "Tisdag",
    "wednesday": "Onsdag",
    "thursday": "Torsdag",
    "friday": "Fredag",
    "saturday": "Lördag",
    "sunday": "Söndag",
}
EN_DAYS = {
    "monday": "Monday",
    "tuesday": "Tuesday",
    "wednesday": "Wednesday",
    "thursday": "Thursday",
    "friday": "Friday",
    "saturday": "Saturday",
    "sunday": "Sunday",
}


def now_stockholm() -> datetime.datetime:
    """Return current datetime in Europe/Stockholm without requiring external tzdata on Windows."""
    try:
        return datetime.datetime.now(ZoneInfo("Europe/Stockholm"))
    except ZoneInfoNotFoundError:
        utc_now = datetime.datetime.now(datetime.timezone.utc)
        year = utc_now.year
        # Last Sunday of March at 01:00 UTC -> CEST (UTC+2)
        mar31 = datetime.datetime(year, 3, 31, 1, 0, tzinfo=datetime.timezone.utc)
        dst_start = mar31 - datetime.timedelta(days=(mar31.weekday() + 1) % 7)
        # Last Sunday of October at 01:00 UTC -> CET (UTC+1)
        oct31 = datetime.datetime(year, 10, 31, 1, 0, tzinfo=datetime.timezone.utc)
        dst_end = oct31 - datetime.timedelta(days=(oct31.weekday() + 1) % 7)
        if dst_start <= utc_now < dst_end:
            tz = datetime.timezone(datetime.timedelta(hours=2), name="CEST")
        else:
            tz = datetime.timezone(datetime.timedelta(hours=1), name="CET")
        return utc_now.astimezone(tz)


def main():
    now = now_stockholm()

    # Optional CLI override for testing a specific weekday (e.g., --day tuesday)
    override_day = None
    if len(sys.argv) >= 3 and sys.argv[1] == "--day":
        cand = sys.argv[2].strip().lower()
        if cand in WEEKDAY_KEYS:
            override_day = cand

    day_key = override_day or WEEKDAY_KEYS[now.weekday()]

    with open(MENUS_PATH, "r", encoding="utf-8") as f:
        menus = json.load(f)

    if day_key in ("monday", "tuesday", "wednesday", "thursday", "friday"):
        mode = "weekday_buffet"
        buffet_day = day_key
        theme_sv = menus["weekdays"][day_key]["theme"]["sv"]
        theme_en = menus["weekdays"][day_key]["theme"]["en"]
        status_sv = f"Dagens meny ({SV_DAYS[day_key]}): {theme_sv} · Buffé 10.00–18.00"
        status_en = f"Today's menu ({EN_DAYS[day_key]}): {theme_en} · Buffet 10:00–18:00"
    elif day_key == "saturday":
        mode = "saturday_alacarte"
        buffet_day = "monday"
        status_sv = "Lördag: À la carte hela dagen 10.00–22.00"
        status_en = "Saturday: À la carte menu all day 10:00–22:00"
    else:
        mode = "sunday_closed"
        buffet_day = "monday"
        status_sv = "Söndag: Stängt · Förhandstitt på måndagens buffé nedan"
        status_en = "Sunday: Closed · Preview Monday's buffet below"

    payload = {
        "activeDay": day_key,
        "buffetDay": buffet_day,
        "mode": mode,
        "date": now.strftime("%Y-%m-%d"),
        "updatedAtStockholm": now.strftime("%Y-%m-%d %H:%M %Z"),
        "dayLabel": {
            "sv": SV_DAYS[day_key],
            "en": EN_DAYS[day_key],
        },
        "statusBanner": {
            "sv": status_sv,
            "en": status_en,
        },
        "updatedBy": "Dwell Café Daily Menu Agent (06:00 Europe/Stockholm)",
    }

    with open(ACTIVE_PATH, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
        f.write("\n")

    print(f"Updated {ACTIVE_PATH}: {day_key} ({mode}) at {payload['updatedAtStockholm']}")


if __name__ == "__main__":
    main()
