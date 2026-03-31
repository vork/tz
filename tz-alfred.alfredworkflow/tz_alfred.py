#!/usr/bin/env python3
"""
Alfred Script Filter for timezone conversion.
Outputs Alfred JSON for live-updating results as you type.
"""

from __future__ import annotations

import json
import os
import sys
import traceback

# Ensure we can import tz_core from the workflow directory
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def alfred_json(items: list[dict]) -> str:
    return json.dumps({"items": items})


def make_item(
    title: str,
    subtitle: str = "",
    arg: str = "",
    icon_path: str = "icon.png",
    valid: bool = True,
    mods: dict | None = None,
) -> dict:
    item = {
        "title": title,
        "subtitle": subtitle,
        "arg": arg,
        "valid": valid,
        "icon": {"path": icon_path},
    }
    if mods:
        item["mods"] = mods
    return item


def error_item(msg: str, detail: str = "") -> list[dict]:
    return [make_item(title=msg, subtitle=detail, valid=False)]


def hint_items() -> list[dict]:
    return [
        make_item(
            title="Type: <time> <from> <to> [date]",
            subtitle="e.g. 08:30AM ET CET  |  3PM LA Germany  |  20:00 NY Tokyo 2025/12/31",
            valid=False,
        )
    ]


def suggest_zones(partial: str) -> list[dict]:
    """Suggest matching zones for partial input."""
    from tz_core import TIMEZONE_ALIASES, CITY_ALIASES, COUNTRY_ALIASES

    upper = partial.upper().strip()
    if not upper:
        return []

    matches = []
    for name in TIMEZONE_ALIASES:
        if name.startswith(upper):
            matches.append((name, TIMEZONE_ALIASES[name]))
    for name in CITY_ALIASES:
        if name.startswith(upper):
            matches.append((name.title(), CITY_ALIASES[name]))
    for name in COUNTRY_ALIASES:
        if name.startswith(upper):
            matches.append((name.title(), COUNTRY_ALIASES[name]))

    items = []
    seen = set()
    for display, iana in matches[:8]:
        if display in seen:
            continue
        seen.add(display)
        items.append(make_item(title=display, subtitle=iana, valid=False))
    return items


def main():
    from tz_core import (
        parse_args,
        split_zone_tokens,
        parse_date,
        convert,
        resolve_timezone,
        friendly_name,
    )

    # Alfred passes query as $1 (scriptargtype=1)
    query = " ".join(sys.argv[1:]).strip() if len(sys.argv) > 1 else ""

    if not query:
        print(alfred_json(hint_items()))
        return

    tokens = query.split()
    time_str, zone_tokens, date_str = parse_args(tokens)

    # Not enough tokens yet — show hints or suggestions
    if len(zone_tokens) < 2:
        if len(zone_tokens) == 1 and resolve_timezone(zone_tokens[0]):
            src_name = friendly_name(zone_tokens[0])
            print(alfred_json([make_item(
                title=f"{time_str} from {src_name} → ...",
                subtitle="Type the target timezone, city, or country",
                valid=False,
            )]))
        elif len(zone_tokens) == 1:
            suggestions = suggest_zones(zone_tokens[0])
            print(alfred_json(suggestions if suggestions else hint_items()))
        else:
            print(alfred_json(hint_items()))
        return

    # Try to split zones
    try:
        source_name, target_name = split_zone_tokens(zone_tokens)
    except ValueError:
        partial = zone_tokens[-1]
        suggestions = suggest_zones(partial)
        if suggestions:
            print(alfred_json(suggestions))
        else:
            print(alfred_json([make_item(
                title=f"Unknown timezone: {' '.join(zone_tokens)}",
                subtitle="Try: ET, PT, CET, LA, NY, London, Germany, Japan, ...",
                valid=False,
            )]))
        return

    # Parse optional date
    target_date = None
    if date_str:
        try:
            target_date = parse_date(date_str)
        except ValueError:
            print(alfred_json(error_item(
                f"Invalid date: {date_str}",
                "Use YYYY/MM/DD, YYYY-MM-DD, DD/MM/YYYY, or DD.MM.YYYY",
            )))
            return

    # Perform conversion
    try:
        r = convert(time_str, source_name, target_name, target_date)
    except ValueError as e:
        print(alfred_json(error_item(str(e), "Check your input format")))
        return

    src = r["source_dt"]
    tgt = r["target_dt"]
    src_friendly = friendly_name(source_name)
    tgt_friendly = friendly_name(target_name)

    src_time = src.strftime("%I:%M %p").lstrip("0")
    tgt_time = tgt.strftime("%I:%M %p").lstrip("0")

    # Offset difference
    diff_hours = (tgt.utcoffset().total_seconds() - src.utcoffset().total_seconds()) / 3600
    diff_str = f"{int(diff_hours):+d}h" if diff_hours == int(diff_hours) else f"{diff_hours:+.1f}h"

    # Date note for title
    date_note = ""
    date_warning = ""
    if r["date_note"]:
        date_note = f"  ({r['date_note']})"
        date_warning = f"  ⚠ {r['date_note']}"

    # ── Main result row: the converted time ─────────────────────────
    title = f"{src_time} {r['source_abbr']}  →  {tgt_time} {r['target_abbr']}{date_note}"
    copy_text = f"{tgt_time} {r['target_abbr']}"

    subtitle = (
        f"{src_friendly} ({r['source_offset']})"
        f"  →  {tgt_friendly} ({r['target_offset']})"
        f"  ·  {diff_str}"
    )

    items = [
        make_item(
            title=title,
            subtitle=subtitle,
            arg=copy_text,
            mods={
                "cmd": {
                    "subtitle": f"Copy: {copy_text}",
                    "arg": copy_text,
                    "valid": True,
                },
                "alt": {
                    "subtitle": f"Copy 24h: {tgt.strftime('%H:%M')} {r['target_abbr']}",
                    "arg": f"{tgt.strftime('%H:%M')} {r['target_abbr']}",
                    "valid": True,
                },
            },
        ),
    ]

    # ── Date row (if day changes) ───────────────────────────────────
    if src.date() != tgt.date():
        items.append(make_item(
            title=f"⚠  {src.strftime('%a, %b %d')}  →  {tgt.strftime('%a, %b %d, %Y')}",
            subtitle=f"{src_friendly}  →  {tgt_friendly}  ·  {r['date_note']}",
            arg=tgt.strftime("%Y-%m-%d"),
        ))
    else:
        # Same-day: show date as info row
        items.append(make_item(
            title=f"{src.strftime('%A, %B %d, %Y')}",
            subtitle=f"{src_friendly} → {tgt_friendly}  ·  {diff_str}",
            arg=src.strftime("%Y-%m-%d"),
            valid=False,
        ))

    print(alfred_json(items))


if __name__ == "__main__":
    try:
        main()
    except Exception:
        # Surface ANY error in Alfred's results so we can debug
        tb = traceback.format_exc()
        error = {
            "items": [
                {
                    "title": "Error in tz workflow",
                    "subtitle": tb.strip().splitlines()[-1],
                    "arg": tb,
                    "valid": False,
                    "icon": {"path": "icon.png"},
                }
            ]
        }
        print(json.dumps(error))
