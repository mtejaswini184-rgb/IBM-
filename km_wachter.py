# km_wachter.py
# KM-Waechter decides when a Vossberg Mobility car needs a service.
# Written in 2013. Nobody has cleaned it up since.

import os

from config_loader import load_settings, get_int

# The maintenance rules are read from settings.cfg (next to this file). A missing or
# malformed value must fail loudly, so there is no silent fallback.
_SETTINGS_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "settings.cfg")
_settings = load_settings(_SETTINGS_PATH)
SERVICE_INTERVAL_KM = get_int(_settings, "service_interval_km", None)
WARN_AT_PERCENT = get_int(_settings, "warn_at_percent", None)
if SERVICE_INTERVAL_KM is None or WARN_AT_PERCENT is None:
    raise ValueError("settings.cfg needs integer service_interval_km and warn_at_percent")


def wear_percent(km_since_service, interval):
    return km_since_service / interval * 100   # share of the service interval used up


def needs_service(car):
    last = car.get("last_service_km")
    if last is None:
        return False                       # unknown reading: never flag on missing data
    km_since = car["odometer"] - last
    pct = wear_percent(km_since, SERVICE_INTERVAL_KM)
    if pct >= WARN_AT_PERCENT:
        return True
    else:
        return False


def check_fleet(fleet):
    flagged = []
    for car in fleet:
        if needs_service(car) == True:
            flagged.append(car["id"])
            print("SERVICE DUE: %s" % car["id"])
    return flagged
