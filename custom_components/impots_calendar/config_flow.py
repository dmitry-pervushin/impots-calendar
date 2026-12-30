"""UI setup and editable location and schedule."""

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, OptionsFlow
from homeassistant.core import callback

from .const import DEFAULTS, DOMAIN
from .parser import department


def schema(values):
    return vol.Schema(
        {
            vol.Required("postal_code", default=values["postal_code"]): str,
            vol.Required(
                "lookahead_months", default=values["lookahead_months"]
            ): vol.All(vol.Coerce(int), vol.Range(min=1, max=36)),
            vol.Required("update_months", default=values["update_months"]): vol.All(
                vol.Coerce(int), vol.Range(min=1, max=12)
            ),
        }
    )


def validate(values):
    values["postal_code"] = values["postal_code"].strip()
    department(values["postal_code"])
    if values["update_months"] > values["lookahead_months"]:
        raise ValueError("Update interval exceeds horizon")


class FiscalConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                validate(user_input)
            except ValueError:
                errors["base"] = "invalid_settings"
            else:
                await self.async_set_unique_id(DOMAIN)
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Impôts Calendar", data=user_input)
        return self.async_show_form(
            step_id="user",
            data_schema=schema({**DEFAULTS, **(user_input or {})}),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(config_entry):
        return FiscalOptionsFlow()


class FiscalOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input=None):
        errors = {}
        if user_input is not None:
            try:
                validate(user_input)
            except ValueError:
                errors["base"] = "invalid_settings"
            else:
                return self.async_create_entry(title="", data=user_input)
        values = {
            **DEFAULTS,
            **self.config_entry.data,
            **self.config_entry.options,
            **(user_input or {}),
        }
        return self.async_show_form(
            step_id="init", data_schema=schema(values), errors=errors
        )
