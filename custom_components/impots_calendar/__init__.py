"""French personal tax calendar."""

from homeassistant.const import Platform

from .const import DEFAULTS
from .coordinator import FiscalCoordinator


async def async_setup_entry(hass, entry):
    coordinator = FiscalCoordinator(
        hass, entry, {**DEFAULTS, **entry.data, **entry.options}
    )
    await coordinator.async_load()
    await coordinator.async_config_entry_first_refresh()
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, [Platform.CALENDAR])
    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    return True


async def async_reload_entry(hass, entry):
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass, entry):
    return await hass.config_entries.async_unload_platforms(entry, [Platform.CALENDAR])
