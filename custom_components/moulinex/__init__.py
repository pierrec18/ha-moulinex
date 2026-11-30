"""Moulinex cloud integration."""

from aiomoulinex import MoulinexAuthenticationError, MoulinexError
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import Platform
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady

from .coordinator import MoulinexCoordinator

PLATFORMS = [Platform.SENSOR, Platform.BINARY_SENSOR, Platform.EVENT]
type MoulinexConfigEntry = ConfigEntry[MoulinexCoordinator]


async def async_setup_entry(hass: HomeAssistant, entry: MoulinexConfigEntry) -> None:
    """Connect one account and forward its platforms."""
    coordinator = MoulinexCoordinator(hass, entry)
    try:
        await coordinator.client.connect()
    except MoulinexAuthenticationError as err:
        await coordinator.async_shutdown()
        raise ConfigEntryAuthFailed("Moulinex authentication expired") from err
    except MoulinexError as err:
        await coordinator.async_shutdown()
        raise ConfigEntryNotReady("Unable to connect to Moulinex") from err
    except BaseException:
        await coordinator.async_shutdown()
        raise
    entry.runtime_data = coordinator
    coordinator.persist_tokens(coordinator.client.tokens)
    try:
        await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    except BaseException:
        await coordinator.async_shutdown()
        raise


async def async_unload_entry(hass: HomeAssistant, entry: MoulinexConfigEntry) -> None:
    """Unload entities and close the MQTT connection."""
    await hass.config_entries.async_unload_platforms_or_raise(entry, PLATFORMS)
    await entry.runtime_data.async_shutdown()
