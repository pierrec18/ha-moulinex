"""UI login and reauthentication for Moulinex accounts."""

import voluptuous as vol
from aiomoulinex import MoulinexAuthenticationError, MoulinexError, Region, login
from homeassistant import config_entries
from homeassistant.const import CONF_PASSWORD, CONF_USERNAME
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
)

from .const import CONF_REGION, CONF_TOKENS, DOMAIN


class MoulinexConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Configure an account using tokens rather than stored passwords."""

    VERSION = 1

    async def async_step_user(self, user_input=None):
        return await self._async_login("user", user_input)

    async def async_step_reauth(self, entry_data):
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input=None):
        return await self._async_login("reauth_confirm", user_input)

    async def _async_login(self, step_id, user_input):
        errors = {}
        reauth = step_id == "reauth_confirm"
        default_region = (
            self._get_reauth_entry().data[CONF_REGION] if reauth else Region.MOULINEX_FR
        )
        if user_input is not None:
            region = Region(user_input.get(CONF_REGION, default_region))
            try:
                tokens = await login(
                    async_get_clientsession(self.hass),
                    user_input[CONF_USERNAME],
                    user_input[CONF_PASSWORD],
                    region,
                )
            except MoulinexAuthenticationError:
                errors["base"] = "invalid_auth"
            except MoulinexError:
                errors["base"] = "cannot_connect"
            else:
                await self.async_set_unique_id(tokens.user_id)
                data = {CONF_REGION: region.value, CONF_TOKENS: tokens.to_dict()}
                if reauth:
                    self._abort_if_unique_id_mismatch(reason="wrong_account")
                    return self.async_update_reload_and_abort(
                        self._get_reauth_entry(), data=data
                    )
                self._abort_if_unique_id_configured()
                return self.async_create_entry(title="Moulinex", data=data)
        schema = {
            vol.Required(CONF_USERNAME): str,
            vol.Required(CONF_PASSWORD): str,
        }
        if not reauth:
            schema[vol.Required(CONF_REGION, default=str(default_region))] = (
                SelectSelector(
                    SelectSelectorConfig(
                        options=[
                            {"value": r.value, "label": f"{r.brand_name} ({r.market})"}
                            for r in Region
                        ],
                        mode=SelectSelectorMode.DROPDOWN,
                    )
                )
            )
        return self.async_show_form(
            step_id=step_id, data_schema=vol.Schema(schema), errors=errors
        )
