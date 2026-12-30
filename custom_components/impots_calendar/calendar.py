"""Expose tax deadlines as date-based, all-day events."""

from datetime import date, timedelta

from homeassistant.components.calendar import CalendarEntity, CalendarEvent
from homeassistant.core import callback
from homeassistant.helpers.event import async_track_time_change
from homeassistant.helpers.update_coordinator import CoordinatorEntity
from homeassistant.util import dt as dt_util

PARALLEL_UPDATES = 0


def convert(item):
    start = date.fromisoformat(item["start"])
    return CalendarEvent(
        start=start,
        end=start + timedelta(days=1),
        summary=item["summary"],
        description=item["description"],
        uid=item["uid"],
    )


async def async_setup_entry(hass, entry, async_add_entities):
    async_add_entities([FiscalCalendar(entry.runtime_data, entry)])


class FiscalCalendar(CoordinatorEntity, CalendarEntity):
    _attr_has_entity_name = True
    _attr_icon = "mdi:calendar-check"
    _attr_supported_features = 0

    def __init__(self, coordinator, entry):
        super().__init__(coordinator)
        self._attr_unique_id = entry.entry_id
        self._attr_name = "Impôts — calendrier fiscal"

    async def async_added_to_hass(self):
        await super().async_added_to_hass()
        self.async_on_remove(
            async_track_time_change(
                self.hass, self._midnight, hour=0, minute=0, second=0
            )
        )

    @callback
    def _midnight(self, now):
        self.async_write_ha_state()

    @property
    def event(self):
        today = dt_util.now().date()
        return next(
            (
                convert(e)
                for e in self.coordinator.data or []
                if date.fromisoformat(e["start"]) >= today
            ),
            None,
        )

    async def async_get_events(self, hass, start_date, end_date):
        return [
            convert(e)
            for e in self.coordinator.data or []
            if dt_util.start_of_local_day(
                date.fromisoformat(e["start"]) + timedelta(days=1)
            )
            > start_date
            and dt_util.start_of_local_day(date.fromisoformat(e["start"])) < end_date
        ]
