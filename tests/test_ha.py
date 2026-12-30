"""Exercise the calendar and refresh contracts against real Home Assistant."""

import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from homeassistant.helpers.update_coordinator import UpdateFailed

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.impots_calendar.calendar import FiscalCalendar, convert
from custom_components.impots_calendar.config_flow import schema, validate
from custom_components.impots_calendar.coordinator import FiscalCoordinator

EVENT = dict(start="2026-05-21", summary="Deadline", description="Details", uid="id")


def test_all_day_contract():
    event = convert(EVENT)
    assert type(event.start) is date
    assert event.end == date(2026, 5, 22)
    assert event.uid == "id"


@pytest.mark.asyncio
async def test_calendar_overlap_and_exclusive_end():
    entity = object.__new__(FiscalCalendar)
    entity.coordinator = SimpleNamespace(data=[EVENT])
    utc = timezone.utc
    assert not await entity.async_get_events(
        None, datetime(2026, 5, 20, tzinfo=utc), datetime(2026, 5, 21, tzinfo=utc)
    )
    assert (
        len(
            await entity.async_get_events(
                None,
                datetime(2026, 5, 21, 12, tzinfo=utc),
                datetime(2026, 5, 22, tzinfo=utc),
            )
        )
        == 1
    )
    assert not await entity.async_get_events(
        None, datetime(2026, 5, 22, tzinfo=utc), datetime(2026, 5, 23, tzinfo=utc)
    )


@pytest.mark.asyncio
async def test_refresh_cache_atomicity_and_monthly_schedule():
    coord = object.__new__(FiscalCoordinator)
    coord.settings = {
        "postal_code": "06000",
        "lookahead_months": 12,
        "update_months": 1,
    }
    coord.store = SimpleNamespace(async_save=AsyncMock())
    coord.snapshot = None

    async def executor(fn, *args):
        return fn(*args)

    coord.hass = SimpleNamespace(async_add_executor_job=executor)

    class Response:
        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            pass

        def raise_for_status(self):
            pass

        async def text(self):
            return "html"

    session = SimpleNamespace(get=lambda *args, **kw: Response())
    now = datetime(2026, 5, 21, 10, tzinfo=timezone.utc)
    with (
        patch(
            "custom_components.impots_calendar.coordinator.dt_util.now",
            return_value=now,
        ),
        patch(
            "custom_components.impots_calendar.coordinator.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.impots_calendar.coordinator.parse_month",
            return_value=[EVENT],
        ) as parse,
    ):
        assert await coord._async_update_data() == [EVENT]
        assert parse.call_count == 13
        assert coord.snapshot["next_update"] == "2026-06-21T10:00:00+00:00"
        await coord._async_update_data()
        assert parse.call_count == 13
    old = coord.snapshot
    with (
        patch(
            "custom_components.impots_calendar.coordinator.dt_util.now",
            return_value=now + timedelta(days=32),
        ),
        patch(
            "custom_components.impots_calendar.coordinator.async_get_clientsession",
            return_value=session,
        ),
        patch(
            "custom_components.impots_calendar.coordinator.parse_month",
            side_effect=ValueError("bad markup"),
        ),
    ):
        with pytest.raises(UpdateFailed):
            await coord._async_update_data()
    assert coord.snapshot is old
    assert coord.store.async_save.await_count == 1


def test_config_validation():
    values = schema(
        {"postal_code": "06000", "lookahead_months": 12, "update_months": 1}
    )({})
    validate(values)
    with pytest.raises(ValueError):
        validate({**values, "update_months": 13})
