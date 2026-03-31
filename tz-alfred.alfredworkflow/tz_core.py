"""
Shared timezone conversion logic.
Used by the CLI (tz) and the Alfred workflow.
"""

from __future__ import annotations

import re
from datetime import datetime, date
from zoneinfo import ZoneInfo

# ── Alias mappings ──────────────────────────────────────────────────────────

TIMEZONE_ALIASES = {
    # US abbreviations
    "ET":  "America/New_York",
    "EST": "America/New_York",
    "EDT": "America/New_York",
    "CT":  "America/Chicago",
    "CST": "America/Chicago",
    "CDT": "America/Chicago",
    "MT":  "America/Denver",
    "MST": "America/Denver",
    "MDT": "America/Denver",
    "PT":  "America/Los_Angeles",
    "PST": "America/Los_Angeles",
    "PDT": "America/Los_Angeles",
    "AKT": "America/Anchorage",
    "AKST": "America/Anchorage",
    "AKDT": "America/Anchorage",
    "HT":  "Pacific/Honolulu",
    "HST": "Pacific/Honolulu",

    # Europe
    "GMT":  "Europe/London",
    "UTC":  "UTC",
    "WET":  "Europe/Lisbon",
    "WEST": "Europe/Lisbon",
    "CET":  "Europe/Berlin",
    "CEST": "Europe/Berlin",
    "EET":  "Europe/Bucharest",
    "EEST": "Europe/Bucharest",
    "BST":  "Europe/London",
    "IST":  "Europe/Dublin",

    # Asia / Pacific
    "JST":  "Asia/Tokyo",
    "KST":  "Asia/Seoul",
    "CST_ASIA": "Asia/Shanghai",
    "HKT":  "Asia/Hong_Kong",
    "SGT":  "Asia/Singapore",
    "ICT":  "Asia/Bangkok",
    "IST_INDIA": "Asia/Kolkata",
    "AEST": "Australia/Sydney",
    "AEDT": "Australia/Sydney",
    "ACST": "Australia/Adelaide",
    "AWST": "Australia/Perth",
    "NZST": "Pacific/Auckland",
    "NZDT": "Pacific/Auckland",
}

CITY_ALIASES = {
    # Short forms
    "LA":  "America/Los_Angeles",
    "SF":  "America/Los_Angeles",
    "NY":  "America/New_York",
    "NYC": "America/New_York",
    "CHI": "America/Chicago",
    "DEN": "America/Denver",
    "SEA": "America/Los_Angeles",
    "MIA": "America/New_York",
    "ATL": "America/New_York",
    "BOS": "America/New_York",
    "DC":  "America/New_York",
    "LV":  "America/Los_Angeles",
    "PHX": "America/Phoenix",
    "DAL": "America/Chicago",
    "HOU": "America/Chicago",

    # Full city names
    "LOS ANGELES":  "America/Los_Angeles",
    "SAN FRANCISCO": "America/Los_Angeles",
    "NEW YORK":     "America/New_York",
    "CHICAGO":      "America/Chicago",
    "DENVER":       "America/Denver",
    "SEATTLE":      "America/Los_Angeles",
    "MIAMI":        "America/New_York",
    "ATLANTA":      "America/New_York",
    "BOSTON":        "America/New_York",
    "WASHINGTON":   "America/New_York",
    "PHOENIX":      "America/Phoenix",
    "DALLAS":       "America/Chicago",
    "HOUSTON":      "America/Chicago",
    "PORTLAND":     "America/Los_Angeles",
    "LAS VEGAS":    "America/Los_Angeles",
    "AUSTIN":       "America/Chicago",
    "DETROIT":      "America/Detroit",
    "MINNEAPOLIS":  "America/Chicago",
    "NASHVILLE":    "America/Chicago",
    "SALT LAKE CITY": "America/Denver",

    # Europe
    "LONDON":       "Europe/London",
    "PARIS":        "Europe/Paris",
    "BERLIN":       "Europe/Berlin",
    "MUNICH":       "Europe/Berlin",
    "FRANKFURT":    "Europe/Berlin",
    "HAMBURG":      "Europe/Berlin",
    "AMSTERDAM":    "Europe/Amsterdam",
    "BRUSSELS":     "Europe/Brussels",
    "MADRID":       "Europe/Madrid",
    "BARCELONA":    "Europe/Madrid",
    "ROME":         "Europe/Rome",
    "MILAN":        "Europe/Rome",
    "VIENNA":       "Europe/Vienna",
    "ZURICH":       "Europe/Zurich",
    "GENEVA":       "Europe/Zurich",
    "LISBON":       "Europe/Lisbon",
    "DUBLIN":       "Europe/Dublin",
    "STOCKHOLM":    "Europe/Stockholm",
    "OSLO":         "Europe/Oslo",
    "COPENHAGEN":   "Europe/Copenhagen",
    "HELSINKI":     "Europe/Helsinki",
    "WARSAW":       "Europe/Warsaw",
    "PRAGUE":       "Europe/Prague",
    "BUDAPEST":     "Europe/Budapest",
    "BUCHAREST":    "Europe/Bucharest",
    "ATHENS":       "Europe/Athens",
    "ISTANBUL":     "Europe/Istanbul",
    "MOSCOW":       "Europe/Moscow",
    "EDINBURGH":    "Europe/London",
    "KIEV":         "Europe/Kiev",
    "KYIV":         "Europe/Kiev",

    # Asia / Pacific
    "TOKYO":        "Asia/Tokyo",
    "OSAKA":        "Asia/Tokyo",
    "SEOUL":        "Asia/Seoul",
    "BEIJING":      "Asia/Shanghai",
    "SHANGHAI":     "Asia/Shanghai",
    "HONG KONG":    "Asia/Hong_Kong",
    "SINGAPORE":    "Asia/Singapore",
    "BANGKOK":      "Asia/Bangkok",
    "MUMBAI":       "Asia/Kolkata",
    "DELHI":        "Asia/Kolkata",
    "BANGALORE":    "Asia/Kolkata",
    "DUBAI":        "Asia/Dubai",
    "TAIPEI":       "Asia/Taipei",
    "JAKARTA":      "Asia/Jakarta",
    "KUALA LUMPUR": "Asia/Kuala_Lumpur",
    "MANILA":       "Asia/Manila",
    "HO CHI MINH":  "Asia/Ho_Chi_Minh",
    "HANOI":        "Asia/Ho_Chi_Minh",

    # Oceania
    "SYDNEY":       "Australia/Sydney",
    "MELBOURNE":    "Australia/Melbourne",
    "BRISBANE":     "Australia/Brisbane",
    "PERTH":        "Australia/Perth",
    "AUCKLAND":     "Pacific/Auckland",
    "WELLINGTON":   "Pacific/Auckland",

    # Americas (non-US)
    "TORONTO":      "America/Toronto",
    "VANCOUVER":    "America/Vancouver",
    "MONTREAL":     "America/Toronto",
    "MEXICO CITY":  "America/Mexico_City",
    "SAO PAULO":    "America/Sao_Paulo",
    "BUENOS AIRES": "America/Argentina/Buenos_Aires",
    "LIMA":         "America/Lima",
    "BOGOTA":       "America/Bogota",
    "SANTIAGO":     "America/Santiago",

    # Africa
    "CAIRO":        "Africa/Cairo",
    "JOHANNESBURG": "Africa/Johannesburg",
    "LAGOS":        "Africa/Lagos",
    "NAIROBI":      "Africa/Nairobi",
    "CASABLANCA":   "Africa/Casablanca",
}

COUNTRY_ALIASES = {
    "US":            "America/New_York",
    "USA":           "America/New_York",
    "UNITED STATES": "America/New_York",
    "UK":            "Europe/London",
    "ENGLAND":       "Europe/London",
    "BRITAIN":       "Europe/London",
    "GREAT BRITAIN": "Europe/London",
    "GERMANY":       "Europe/Berlin",
    "FRANCE":        "Europe/Paris",
    "SPAIN":         "Europe/Madrid",
    "ITALY":         "Europe/Rome",
    "NETHERLANDS":   "Europe/Amsterdam",
    "BELGIUM":       "Europe/Brussels",
    "SWITZERLAND":   "Europe/Zurich",
    "AUSTRIA":       "Europe/Vienna",
    "PORTUGAL":      "Europe/Lisbon",
    "IRELAND":       "Europe/Dublin",
    "SWEDEN":        "Europe/Stockholm",
    "NORWAY":        "Europe/Oslo",
    "DENMARK":       "Europe/Copenhagen",
    "FINLAND":       "Europe/Helsinki",
    "POLAND":        "Europe/Warsaw",
    "CZECH REPUBLIC": "Europe/Prague",
    "CZECHIA":       "Europe/Prague",
    "HUNGARY":       "Europe/Budapest",
    "ROMANIA":       "Europe/Bucharest",
    "GREECE":        "Europe/Athens",
    "TURKEY":        "Europe/Istanbul",
    "RUSSIA":        "Europe/Moscow",
    "UKRAINE":       "Europe/Kiev",
    "JAPAN":         "Asia/Tokyo",
    "KOREA":         "Asia/Seoul",
    "SOUTH KOREA":   "Asia/Seoul",
    "CHINA":         "Asia/Shanghai",
    "INDIA":         "Asia/Kolkata",
    "THAILAND":      "Asia/Bangkok",
    "VIETNAM":       "Asia/Ho_Chi_Minh",
    "PHILIPPINES":   "Asia/Manila",
    "INDONESIA":     "Asia/Jakarta",
    "MALAYSIA":      "Asia/Kuala_Lumpur",
    "SINGAPORE":     "Asia/Singapore",
    "UAE":           "Asia/Dubai",
    "AUSTRALIA":     "Australia/Sydney",
    "NEW ZEALAND":   "Pacific/Auckland",
    "CANADA":        "America/Toronto",
    "MEXICO":        "America/Mexico_City",
    "BRAZIL":        "America/Sao_Paulo",
    "ARGENTINA":     "America/Argentina/Buenos_Aires",
    "COLOMBIA":      "America/Bogota",
    "CHILE":         "America/Santiago",
    "PERU":          "America/Lima",
    "EGYPT":         "Africa/Cairo",
    "SOUTH AFRICA":  "Africa/Johannesburg",
    "NIGERIA":       "Africa/Lagos",
    "KENYA":         "Africa/Nairobi",
    "MOROCCO":       "Africa/Casablanca",
}


def resolve_timezone(name: str) -> str | None:
    """Resolve a timezone name/alias/city/country to an IANA timezone string."""
    upper = name.upper().strip()

    if upper in TIMEZONE_ALIASES:
        return TIMEZONE_ALIASES[upper]
    if upper in CITY_ALIASES:
        return CITY_ALIASES[upper]
    if upper in COUNTRY_ALIASES:
        return COUNTRY_ALIASES[upper]

    try:
        ZoneInfo(name)
        return name
    except (KeyError, Exception):
        pass

    return None


def friendly_name(input_name: str) -> str:
    """Return a friendly display name for a timezone input."""
    upper = input_name.upper().strip()
    # For abbreviations, return as-is uppercased
    if upper in TIMEZONE_ALIASES:
        return upper
    # Short city codes (2-3 letter all-caps entries) — keep uppercase
    if upper in CITY_ALIASES and len(upper) <= 3 and upper.isalpha():
        return upper
    # For cities/countries, return title-cased
    if upper in CITY_ALIASES or upper in COUNTRY_ALIASES:
        return input_name.strip().title()
    # IANA name: extract city part
    if "/" in input_name:
        return input_name.split("/")[-1].replace("_", " ")
    return input_name.strip()


def parse_time(time_str: str) -> tuple[int, int]:
    """Parse a time string like '08:30AM', '20:00', '8PM' into (hour, minute)."""
    time_str = time_str.strip().upper()

    m = re.match(r'^(\d{1,2})(AM|PM)$', time_str)
    if m:
        hour = int(m.group(1))
        ampm = m.group(2)
        if ampm == "AM" and hour == 12:
            hour = 0
        elif ampm == "PM" and hour != 12:
            hour += 12
        return hour, 0

    m = re.match(r'^(\d{1,2}):(\d{2})\s*(AM|PM)$', time_str)
    if m:
        hour = int(m.group(1))
        minute = int(m.group(2))
        ampm = m.group(3)
        if ampm == "AM" and hour == 12:
            hour = 0
        elif ampm == "PM" and hour != 12:
            hour += 12
        return hour, minute

    m = re.match(r'^(\d{1,2}):(\d{2})$', time_str)
    if m:
        return int(m.group(1)), int(m.group(2))

    raise ValueError(f"Cannot parse time: '{time_str}'")


def parse_date(date_str: str) -> date:
    """Parse date in YYYY/MM/DD, YYYY-MM-DD, DD/MM/YYYY, DD.MM.YYYY format."""
    for fmt in ("%Y/%m/%d", "%Y-%m-%d", "%d/%m/%Y", "%d.%m.%Y"):
        try:
            return datetime.strptime(date_str, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"Cannot parse date: '{date_str}'")


def parse_args(args: list[str]) -> tuple[str, list[str], str | None]:
    """Parse arguments into (time_str, zone_tokens, date_str)."""
    if not args:
        return "", [], None

    time_str = args[0]
    rest = args[1:]

    date_str = None
    if rest:
        try:
            parse_date(rest[-1])
            date_str = rest[-1]
            rest = rest[:-1]
        except ValueError:
            pass

    rest = [t for t in rest if t.lower() != "to"]
    return time_str, rest, date_str


def split_zone_tokens(tokens: list[str]) -> tuple[str, str]:
    """Split token list into source and target timezone names."""
    if len(tokens) < 2:
        raise ValueError("Need at least a source and target timezone.")

    for split_at in range(1, len(tokens)):
        source_candidate = " ".join(tokens[:split_at])
        target_candidate = " ".join(tokens[split_at:])
        if resolve_timezone(source_candidate) and resolve_timezone(target_candidate):
            return source_candidate, target_candidate

    source = tokens[0]
    target = " ".join(tokens[1:])
    if resolve_timezone(source) and resolve_timezone(target):
        return source, target

    source = " ".join(tokens[:-1])
    target = tokens[-1]
    if resolve_timezone(source) and resolve_timezone(target):
        return source, target

    raise ValueError(
        f"Cannot resolve timezones from: {' '.join(tokens)}\n"
        f"  Tried: '{tokens[0]}' and '{' '.join(tokens[1:])}'"
    )


def format_offset(dt: datetime) -> str:
    """Format UTC offset like +02:00 or -05:00."""
    offset = dt.utcoffset()
    if offset is None:
        return ""
    total = int(offset.total_seconds())
    sign = "+" if total >= 0 else "-"
    total = abs(total)
    hours, remainder = divmod(total, 3600)
    minutes = remainder // 60
    return f"{sign}{hours:02d}:{minutes:02d}"


def tz_abbrev(dt: datetime) -> str:
    """Get the timezone abbreviation for a datetime."""
    return dt.strftime("%Z")


def convert(
    time_str: str,
    source_name: str,
    target_name: str,
    target_date: date | None = None,
) -> dict:
    """
    Perform a timezone conversion. Returns a dict with all result fields:
      source_dt, target_dt, source_abbr, target_abbr,
      source_offset, target_offset, date_note,
      source_tz_name, target_tz_name
    """
    hour, minute = parse_time(time_str)

    if target_date is None:
        target_date = date.today()

    source_tz_iana = resolve_timezone(source_name)
    target_tz_iana = resolve_timezone(target_name)

    if not source_tz_iana:
        raise ValueError(f"Unknown timezone/city/country: '{source_name}'")
    if not target_tz_iana:
        raise ValueError(f"Unknown timezone/city/country: '{target_name}'")

    source_tz = ZoneInfo(source_tz_iana)
    target_tz = ZoneInfo(target_tz_iana)

    source_dt = datetime(
        target_date.year, target_date.month, target_date.day,
        hour, minute, tzinfo=source_tz,
    )
    target_dt = source_dt.astimezone(target_tz)

    date_note = ""
    if source_dt.date() != target_dt.date():
        diff = (target_dt.date() - source_dt.date()).days
        if diff == 1:
            date_note = "next day"
        elif diff == -1:
            date_note = "previous day"
        else:
            date_note = f"{diff:+d} days"

    return {
        "source_dt": source_dt,
        "target_dt": target_dt,
        "source_abbr": tz_abbrev(source_dt),
        "target_abbr": tz_abbrev(target_dt),
        "source_offset": format_offset(source_dt),
        "target_offset": format_offset(target_dt),
        "date_note": date_note,
        "source_tz_name": source_tz_iana,
        "target_tz_name": target_tz_iana,
    }
