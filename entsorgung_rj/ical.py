"""Pure RFC 5545 iCalendar (.ics) serialization (zero I/O, Worker-safe)."""

from __future__ import annotations

import datetime as dt
from typing import TYPE_CHECKING, Any

from entsorgung_rj.models import WasteCategory, get_category_name, parse_schedule_date
from entsorgung_rj.repair_cafe import DESCRIPTION, REPAIR_CAFES, TZID, VTIMEZONE

if TYPE_CHECKING:
    from collections.abc import Iterable

    from entsorgung_rj.models import DistrictSchedule

ICS_PRODID = "-//Entsorgung RJ//Rapperswil-Jona//EN"


def escape_ics_text(value: str) -> str:
    """Escape special characters in an RFC 5545 TEXT property value."""
    return (
        value.replace("\\", "\\\\")
        .replace(";", r"\;")
        .replace(",", r"\,")
        .replace("\r\n", r"\n")
        .replace("\n", r"\n")
    )


def calendar_filename(
    district_id: int,
    categories: Iterable[WasteCategory] | None = None,
) -> str:
    """Suggested download name, e.g. `entsorgung-kreis-2-kehricht-papier.ics`.

    Categories are listed in ID order; none or all of them add no suffix.
    """
    selected = set(categories or ())
    parts = [f"entsorgung-kreis-{district_id}"]
    if selected != set(WasteCategory):
        parts.extend(c.name.lower() for c in sorted(selected))
    return "-".join(parts) + ".ics"


def format_ics(
    district_name: str,
    schedules: list[dict[str, Any]],
    *,
    cal_name: str | None = None,
    prodid: str = ICS_PRODID,
    now: dt.datetime | None = None,
    repair_cafes: bool = False,
) -> str:
    """Format collection schedules as an RFC 5545 iCalendar (.ics) document.

    With `repair_cafes`, the Repair Café dates (see `entsorgung_rj.repair_cafe`)
    are added as timed events.
    """
    timestamp = now or dt.datetime.now(dt.timezone.utc)
    if timestamp.tzinfo is None:
        timestamp = timestamp.replace(tzinfo=dt.timezone.utc)
    now_stamp = timestamp.astimezone(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")

    escaped_district = escape_ics_text(district_name)
    calendar_name = escape_ics_text(cal_name or f"Entsorgung {district_name}")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        f"PRODID:{prodid}",
        f"X-WR-CALNAME:{calendar_name}",
    ]
    if repair_cafes:
        lines.extend(VTIMEZONE)
    for item in schedules:
        date = parse_schedule_date(item)
        next_day = date + dt.timedelta(days=1)
        cat_name = escape_ics_text(get_category_name(item))
        item_id = item.get("id", date.isoformat())
        cat_id = item.get("category_id", 0)
        uid = f"entsorgung-rj-{item_id}-{cat_id}@adaptit.ch"
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{uid}",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;VALUE=DATE:{date.strftime('%Y%m%d')}",
                f"DTEND;VALUE=DATE:{next_day.strftime('%Y%m%d')}",
                f"SUMMARY:{cat_name}",
                f"LOCATION:{escaped_district}",
                "END:VEVENT",
            ],
        )
    if repair_cafes:
        lines.extend(_repair_cafe_events(now_stamp))
    lines.append("END:VCALENDAR")
    return "\r\n".join(lines) + "\r\n"


def _repair_cafe_events(now_stamp: str) -> list[str]:
    lines: list[str] = []
    for cafe in REPAIR_CAFES:
        start = dt.datetime.combine(cafe.date, cafe.start)
        end = dt.datetime.combine(cafe.date, cafe.end)
        lines.extend(
            [
                "BEGIN:VEVENT",
                f"UID:{cafe.uid}",
                f"DTSTAMP:{now_stamp}",
                f"DTSTART;TZID={TZID}:{start:%Y%m%dT%H%M%S}",
                f"DTEND;TZID={TZID}:{end:%Y%m%dT%H%M%S}",
                f"SUMMARY:{escape_ics_text(cafe.title)}",
                f"LOCATION:{escape_ics_text(cafe.location)}",
                f"DESCRIPTION:{escape_ics_text(DESCRIPTION)}",
            ],
        )
        if cafe.url:
            lines.append(f"URL:{cafe.url}")
        lines.append("END:VEVENT")
    return lines


def format_schedule_ics(
    schedule: DistrictSchedule,
    *,
    cal_name: str | None = None,
    prodid: str = ICS_PRODID,
    now: dt.datetime | None = None,
) -> str:
    """Format a `DistrictSchedule` as an RFC 5545 iCalendar (.ics) document."""
    return format_ics(
        schedule.district_name,
        schedule.schedules,
        cal_name=cal_name,
        prodid=prodid,
        now=now,
    )
