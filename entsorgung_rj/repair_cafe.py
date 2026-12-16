"""Repair Café dates in Rapperswil-Jona, from the city's printed waste calendar.

The Entsorgung RJ backend does not publish these, so they are listed here by hand
and need updating once a year when the new calendar comes out. They are the same for
every district and are added to a feed only when asked for (`?repaircafe=1`).
"""

from __future__ import annotations

import datetime as dt
from dataclasses import dataclass

TZID = "Europe/Zurich"

# Standard Central European rules (CET/CEST since 1996), enough for any date here.
VTIMEZONE = (
    "BEGIN:VTIMEZONE",
    f"TZID:{TZID}",
    "BEGIN:DAYLIGHT",
    "TZOFFSETFROM:+0100",
    "TZOFFSETTO:+0200",
    "TZNAME:CEST",
    "DTSTART:19700329T020000",
    "RRULE:FREQ=YEARLY;BYMONTH=3;BYDAY=-1SU",
    "END:DAYLIGHT",
    "BEGIN:STANDARD",
    "TZOFFSETFROM:+0200",
    "TZOFFSETTO:+0100",
    "TZNAME:CET",
    "DTSTART:19701025T030000",
    "RRULE:FREQ=YEARLY;BYMONTH=10;BYDAY=-1SU",
    "END:STANDARD",
    "END:VTIMEZONE",
)


@dataclass(frozen=True)
class RepairCafe:
    """One Repair Café session, in local Zurich time."""

    date: dt.date
    start: dt.time
    end: dt.time
    title: str
    location: str
    url: str | None = None

    @property
    def uid(self) -> str:
        slug = "ost" if "OST" in self.title else "rj"
        return f"repaircafe-{slug}-{self.date:%Y%m%d}@entsorgung-rj"


_RJ = {
    "start": dt.time(10, 0),
    "end": dt.time(15, 0),
    "title": "Repair Café RJ",
    "location": (
        "Kinder- und Jugendzentrum, Zeughausareal / coredump.ch, "
        "Eichwiesstrasse 4, 8645 Jona"
    ),
}
_OST = {
    "start": dt.time(15, 0),
    "end": dt.time(18, 0),
    "title": "Repair Café @ OST",
    "location": (
        "OST – Ostschweizer Fachhochschule, Campus Rapperswil-Jona, Gebäude 1, "
        "Oberseestrasse 10, 8640 Rapperswil"
    ),
}

REPAIR_CAFES: tuple[RepairCafe, ...] = (
    RepairCafe(dt.date(2027, 2, 20), **_RJ),
    RepairCafe(dt.date(2027, 4, 3), **_RJ),
    RepairCafe(
        dt.date(2027, 5, 20),
        **_OST,
        url="https://www.ost.ch/nachhaltigkeitswoche",
    ),
    RepairCafe(dt.date(2027, 6, 12), **_RJ),
    RepairCafe(dt.date(2027, 9, 11), **_RJ),
    RepairCafe(dt.date(2027, 11, 11), **_OST),
    RepairCafe(dt.date(2027, 12, 11), **_RJ),
)

DESCRIPTION = "Gemeinsam defekte Geräte reparieren statt wegwerfen."
