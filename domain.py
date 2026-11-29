import re
from datetime import datetime, timezone

TYPES = ["Four Wheeler", "Motorcycle", "Commercial Goods", "Public Transport"]
STAGES = ["Pending", "Processing", "Ready", "Delivered"]
SLABS = [(1000, 1500), (1300, 3000), (1600, 5000), (2000, 8000)]


class Problem(Exception):
    def __init__(self, message, status=400):
        self.message, self.status = message, status


def text(data, key, maximum=80):
    value = data.get(key)
    if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum:
        raise Problem(f"Enter a valid {key.replace('_', ' ')} (up to {maximum} characters).")
    return value.strip()


def integer(data, key, low, high):
    raw = str(data.get(key, ""))
    if not re.fullmatch(r"[0-9]{1,10}", raw) or not low <= int(raw) <= high:
        raise Problem(f"{key.replace('_', ' ').title()} must be a whole number from {low} to {high}.")
    return int(raw)


def choice(data, key, options):
    if data.get(key) not in options:
        raise Problem(f"Select a valid {key.replace('_', ' ')}.")
    return data[key]


def date_value(data, key):
    try:
        return datetime.strptime(text(data, key), "%Y-%m-%d")
    except ValueError:
        raise Problem(f"Enter a valid date for {key.replace('_', ' ')}.")


def registration(value):
    if not isinstance(value, str):
        raise Problem("Enter a registration number.")
    value = re.sub(r"\s+", "", value).upper()
    if not re.fullmatch(r"[A-Z]{1,6}-[0-9]{1,7}", value):
        raise Problem("Use a registration such as DEMO-123.")
    return value


def now():
    return datetime.now(timezone.utc)


def estimate(data):
    category = choice(data, "category", TYPES)
    choice(data, "tax_category", ["Annual token tax"])
    cc = integer(data, "engine_cc", 1, 30000)
    years = integer(data, "years", 1, 20)
    if category == TYPES[0]:
        lower, rate, rule = 1, 15000, "Above 2,000 cc"
        for ceiling, amount in SLABS:
            if cc <= ceiling:
                rate, rule = amount, f"{lower:,}–{ceiling:,} cc"
                break
            lower = ceiling + 1
    elif category == TYPES[1]:
        rate, rule = (500, "Up to 125 cc") if cc <= 125 else (1000, "Above 125 cc")
    else:
        rate = 10000 if category == TYPES[2] else 8000
        rule = f"{category} flat rate"
    return dict(
        category=category, rule=rule, annual_rate=rate, years=years, currency="PKR", total=rate * years
    )
