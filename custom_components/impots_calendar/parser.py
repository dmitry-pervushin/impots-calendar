"""Parse the public calendar without inventing unpublished deadlines."""

import calendar
import hashlib
import re
import unicodedata
from datetime import date

from bs4 import BeautifulSoup

MONTHS = "janvier fevrier mars avril mai juin juillet aout septembre octobre novembre decembre".split()


def normalized(text):
    return "".join(
        c
        for c in unicodedata.normalize("NFD", text.lower())
        if unicodedata.category(c) != "Mn"
    )


def add_months(day, months):
    year, month = divmod(day.year * 12 + day.month - 1 + months, 12)
    return date(year, month + 1, min(day.day, calendar.monthrange(year, month + 1)[1]))


def department(postal_code):
    if not re.fullmatch(r"\d{5}", postal_code):
        raise ValueError("A five-digit French postal code is required")
    prefix = int(postal_code[:2])
    if prefix in (97, 98):
        dep = int(postal_code[:3])
        if dep not in (971, 972, 973, 974, 976):
            raise ValueError("Unsupported overseas postal code")
        return dep
    if not 1 <= prefix <= 95:
        raise ValueError("Invalid French department")
    # Both Corsican departments belong to the same fiscal filing zone.
    return prefix


def applies(text, dep):
    text = normalized(text).replace("–", "-")
    ranges = re.findall(
        r"departements?\s*(?:n[°o]\s*)?(\d{1,3})\s*(?:a|au|-)\s*(\d{1,3})", text
    )
    if ranges:
        return any(int(lo) <= dep <= int(hi) for lo, hi in ranges)
    # Fail explicitly for an unknown geographic restriction instead of silently
    # showing a deadline for the wrong department. Generic mentions are harmless.
    if re.search(r"pour les departements?\s+(?:n[°o]|[0-9])", text):
        raise ValueError("Unrecognized department restriction")
    return True


def parse_month(html, month, dep):
    soup = BeautifulSoup(html, "html.parser")
    heading = soup.select_one("#mois_calendrier")
    root = soup.select_one("#calendrier_items")
    if heading is None or root is None:
        raise ValueError("Fiscal calendar markup is missing")
    expected = f"{MONTHS[month.month - 1]} {month.year}"
    if normalized(heading.get_text(" ", strip=True)) != expected:
        raise ValueError("Server returned a different month")
    events = []
    day = None
    for node in root.select("h3, .fr-card"):
        if node.name == "h3":
            match = re.search(r"\b(\d{1,2})\b", node.get_text(" ", strip=True))
            if not match:
                raise ValueError("Missing event date")
            day = date(month.year, month.month, int(match[1]))
            continue
        title = node.select_one(".fr-card__title")
        desc = node.select_one(".fr-card__desc")
        if day is None or title is None or desc is None:
            raise ValueError("Incomplete calendar event")
        summary = " ".join(title.stripped_strings)
        description = " ".join(desc.stripped_strings)
        if applies(summary + " " + description, dep):
            uid = hashlib.sha256(f"{day}:{summary}".encode()).hexdigest()[:24]
            events.append(
                dict(
                    start=day.isoformat(),
                    summary=summary,
                    description=description,
                    uid=uid,
                )
            )
    return events
