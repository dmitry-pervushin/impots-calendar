"""Fetch monthly pages atomically and retain the last successful snapshot."""

import logging
from datetime import date, datetime, timedelta

from aiohttp import ClientError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .const import DOMAIN, URL
from .parser import add_months, department, parse_month

_LOGGER = logging.getLogger(__name__)


class FiscalCoordinator(DataUpdateCoordinator):
    def __init__(self, hass, entry, settings):
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            config_entry=entry,
            update_interval=timedelta(hours=1),
        )
        self.settings = settings
        self.store = Store(hass, 1, f"{DOMAIN}.{entry.entry_id}")
        self.snapshot = None

    async def async_load(self):
        cached = await self.store.async_load()
        if cached and cached.get("settings") == self.settings:
            self.snapshot = cached

    async def _async_update_data(self):
        now = dt_util.now()
        if self.snapshot and now < dt_util.as_local(
            datetime.fromisoformat(self.snapshot["next_update"])
        ):
            return self.snapshot["events"]
        try:
            start = now.date()
            end = add_months(start, self.settings["lookahead_months"])
            month = start.replace(day=1)
            events = {}
            session = async_get_clientsession(self.hass)
            while month <= end:
                async with session.get(
                    f"{URL}/{month:%Y-%m}?filter=part", timeout=30
                ) as response:
                    response.raise_for_status()
                    html = await response.text()
                parsed = await self.hass.async_add_executor_job(
                    parse_month, html, month, department(self.settings["postal_code"])
                )
                for event in parsed:
                    if start <= date.fromisoformat(event["start"]) < end:
                        events[event["uid"]] = event
                month = add_months(month, 1)
            next_day = add_months(start, self.settings["update_months"])
            next_update = now.replace(
                year=next_day.year, month=next_day.month, day=next_day.day
            )
            snapshot = {
                "settings": self.settings,
                "next_update": next_update.isoformat(),
                "events": sorted(
                    events.values(), key=lambda e: (e["start"], e["summary"])
                ),
            }
            await self.store.async_save(snapshot)
            self.snapshot = snapshot
            return snapshot["events"]
        except (ClientError, TimeoutError, ValueError, OSError) as err:
            raise UpdateFailed(f"Unable to update fiscal calendar: {err}") from err
