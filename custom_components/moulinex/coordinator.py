"""Dispatch cloud pushes to Home Assistant entities."""

import logging

from aiomoulinex import (
    AuthenticationFailed,
    Event,
    MoulinexClient,
    Region,
    Tokens,
    TokensUpdated,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import CONF_REGION, CONF_TOKENS

_LOGGER = logging.getLogger(__name__)


class MoulinexCoordinator(DataUpdateCoordinator[None]):
    """One persistent, read-only cloud connection per account."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name="Moulinex")
        self.entry = entry
        self.client = MoulinexClient(
            async_get_clientsession(hass),
            Tokens.from_dict(entry.data[CONF_TOKENS]),
            Region(entry.data[CONF_REGION]),
        )
        self._remove_listener = self.client.add_listener(self._handle_event)

    @callback
    def persist_tokens(self, tokens: Tokens) -> None:
        """Keep refreshed tokens without storing the account password."""
        data = tokens.to_dict()
        if self.entry.data.get(CONF_TOKENS) != data:
            self.hass.config_entries.async_update_entry(
                self.entry, data={**self.entry.data, CONF_TOKENS: data}
            )

    @callback
    def _handle_event(self, event: Event) -> None:
        if isinstance(event, TokensUpdated):
            self.persist_tokens(event.tokens)
        elif isinstance(event, AuthenticationFailed):
            self.entry.async_start_reauth(self.hass)
        self.async_set_updated_data(None)

    async def async_shutdown(self) -> None:
        """Remove callbacks before closing the client."""
        await super().async_shutdown()
        if remove_listener := getattr(self, "_remove_listener", None):
            self._remove_listener = None
            remove_listener()
            await self.client.disconnect()
