"""Regression cases based on the official 2026 filing calendar."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location(
    "parser", ROOT / "custom_components/impots_calendar/parser.py"
)
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)


@pytest.mark.parametrize(
    "postcode,dep",
    [
        ("06000", 6),
        ("75001", 75),
        ("20000", 20),
        ("20200", 20),
        ("97100", 971),
        ("97600", 976),
    ],
)
def test_departments(postcode, dep):
    assert p.department(postcode) == dep


@pytest.mark.parametrize("postcode", ["00000", "99000", "98000", "abcde", "6000"])
def test_invalid_postcode(postcode):
    with pytest.raises(ValueError):
        p.department(postcode)


@pytest.mark.parametrize(
    "dep,days",
    [
        (6, {15, 19, 21}),
        (20, {15, 19, 28}),
        (54, {15, 19, 28}),
        (55, {15, 19}),
        (976, {15, 19}),
    ],
)
def test_real_may(dep, days):
    events = p.parse_month(
        (ROOT / "tests/fixtures/may.html").read_text(), date(2026, 5, 1), dep
    )
    assert {date.fromisoformat(e["start"]).day for e in events} == days


def test_june_zone_three():
    html = (ROOT / "tests/fixtures/june.html").read_text()
    assert any(
        e["start"] == "2026-06-04" for e in p.parse_month(html, date(2026, 6, 1), 75)
    )
    assert not any(
        e["start"] == "2026-06-04" for e in p.parse_month(html, date(2026, 6, 1), 6)
    )


def test_unknown_markup_and_wrong_month():
    with pytest.raises(ValueError):
        p.parse_month("<html/>", date(2026, 5, 1), 6)
    with pytest.raises(ValueError):
        p.parse_month(
            (ROOT / "tests/fixtures/may.html").read_text(), date(2027, 5, 1), 6
        )


def test_calendar_month_arithmetic():
    assert p.add_months(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert p.add_months(date(2028, 2, 29), 12) == date(2029, 2, 28)


def test_generic_mention_does_not_remove_paper_deadline():
    assert p.applies("selon le numéro de votre département", 75)
    with pytest.raises(ValueError):
        p.applies("pour les départements n° inconnus", 6)
