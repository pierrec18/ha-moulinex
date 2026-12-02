"""Exercise the HA adapter with the real library models and a fake cloud client."""

import asyncio
from datetime import UTC, datetime
from pathlib import Path
from types import MappingProxyType, SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from aiomoulinex import (
    Appliance,
    ApplianceAdded,
    ApplianceShadow,
    ApplianceState,
    ApplianceUpdated,
    AuthenticationFailed,
    CookingStatus,
    MoulinexAuthenticationError,
    MoulinexConnectionError,
    Tokens,
    TokensUpdated,
)
from homeassistant import loader
from homeassistant.config_entries import ConfigEntries, ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.data_entry_flow import AbortFlow
from homeassistant.exceptions import ConfigEntryAuthFailed, ConfigEntryNotReady
from homeassistant.helpers import area_registry, device_registry, entity_registry, frame
from homeassistant.setup import async_setup_component

from custom_components.moulinex import async_setup_entry, async_unload_entry
from custom_components.moulinex.binary_sensor import MoulinexConnectivity
from custom_components.moulinex.config_flow import MoulinexConfigFlow
from custom_components.moulinex.coordinator import MoulinexCoordinator
from custom_components.moulinex.entity import async_discover_appliances
from custom_components.moulinex.sensor import SENSORS, MoulinexSensor

TOKENS = Tokens("access", "header.eyJzdWIiOiJhY2NvdW50In0.signature", "refresh")
APPLIANCE = Appliance("Robot", "companion", "test-device", domain="PRO_COM")


@pytest.fixture
async def hass(tmp_path):
    instance = HomeAssistant(str(tmp_path))
    instance.config_entries = ConfigEntries(instance, {})
    await instance.config_entries.async_initialize()
    yield instance
    await instance.async_stop()


@pytest.fixture
def entry(hass):
    result = ConfigEntry(
        version=1,
        minor_version=1,
        domain="moulinex",
        title="Moulinex",
        data={"tokens": TOKENS.to_dict(), "region": "moulinex_fr"},
        options={},
        source="user",
        unique_id="account",
        discovery_keys=MappingProxyType({}),
        subentries_data=[],
    )
    hass.config_entries._entries[result.entry_id] = result
    return result


@pytest.fixture
def client():
    return SimpleNamespace(
        connected=True,
        tokens=TOKENS,
        appliances={APPLIANCE.thing_uuid: APPLIANCE},
        states={
            APPLIANCE.thing_uuid: ApplianceState(
                shadow=ApplianceShadow(connected=True),
                status=CookingStatus(
                    datetime.now(UTC),
                    raw_state="keepWarm",
                    remaining_time=2318,
                    temperature=65,
                    program_key="MANUAL",
                ),
            )
        },
        add_listener=MagicMock(return_value=callback(lambda: None)),
        connect=AsyncMock(),
        disconnect=AsyncMock(),
    )


@pytest.fixture
def coordinator(hass, entry, client):
    with (
        patch(
            "custom_components.moulinex.coordinator.MoulinexClient", return_value=client
        ),
        patch("custom_components.moulinex.coordinator.async_get_clientsession"),
    ):
        return MoulinexCoordinator(hass, entry)


async def test_live_values_and_no_stale_state(coordinator, client):
    sensors = {d.key: MoulinexSensor(coordinator, APPLIANCE, d) for d in SENSORS}
    connectivity = MoulinexConnectivity(coordinator, APPLIANCE)
    assert sensors["remaining_time"].native_value == 2318
    assert sensors["temperature"].native_value == 65
    assert sensors["state"].native_value == "keep_warm"
    assert sensors["recipe"].native_value is None
    assert connectivity.is_on is True
    client.states[APPLIANCE.thing_uuid] = ApplianceState(
        shadow=ApplianceShadow(connected=False)
    )
    assert connectivity.available and connectivity.is_on is False
    assert sensors["state"].available
    assert sensors["state"].native_value == "offline"
    assert sensors["remaining_time"].native_value is None
    client.connected = False
    assert not connectivity.available
    assert all(not sensor.available for sensor in sensors.values())
    client.connected = True
    client.appliances.clear()
    assert not connectivity.available


async def test_pushes_token_refresh_and_reauth(coordinator, entry, hass):
    listener = MagicMock()
    remove = coordinator.async_add_listener(listener)
    coordinator._handle_event(ApplianceUpdated(APPLIANCE, ApplianceState()))
    listener.assert_called_once()
    updated = Tokens("new-access", TOKENS.id_token, "new-refresh")
    coordinator._handle_event(TokensUpdated(updated))
    assert entry.data["tokens"] == updated.to_dict()
    assert "password" not in entry.data
    with patch.object(ConfigEntry, "async_start_reauth") as reauth:
        coordinator._handle_event(
            AuthenticationFailed(MoulinexAuthenticationError("expired"))
        )
        reauth.assert_called_once_with(hass)
    remove()
    await coordinator.async_shutdown()
    coordinator.client.disconnect.assert_awaited_once()


async def test_dynamic_discovery(entry, coordinator, client):
    entry.runtime_data = coordinator
    add = MagicMock()
    async_discover_appliances(entry, add, lambda a: [a.thing_uuid])
    assert add.call_count == 1
    callback = client.add_listener.call_args.args[0]
    callback(ApplianceAdded(APPLIANCE))
    assert add.call_count == 1
    callback(ApplianceAdded(Appliance("Second robot", "companion", "new-device")))
    assert add.call_count == 2


@pytest.mark.parametrize(
    "error,expected",
    [
        (MoulinexAuthenticationError("expired"), ConfigEntryAuthFailed),
        (MoulinexConnectionError("offline"), ConfigEntryNotReady),
    ],
)
async def test_setup_failure_closes_client(hass, entry, coordinator, error, expected):
    coordinator.client.connect.side_effect = error
    with patch(
        "custom_components.moulinex.MoulinexCoordinator", return_value=coordinator
    ):
        with pytest.raises(expected):
            await async_setup_entry(hass, entry)
    coordinator.client.disconnect.assert_awaited_once()


async def test_setup_and_unload(hass, entry, coordinator):
    with (
        patch(
            "custom_components.moulinex.MoulinexCoordinator", return_value=coordinator
        ),
        patch.object(
            ConfigEntries, "async_forward_entry_setups", new_callable=AsyncMock
        ),
        patch.object(
            ConfigEntries,
            "async_unload_platforms_or_raise",
            new_callable=AsyncMock,
            return_value=True,
        ),
    ):
        await async_setup_entry(hass, entry)
        assert entry.runtime_data is coordinator
        await async_unload_entry(hass, entry)
    coordinator.client.disconnect.assert_awaited_once()


async def test_config_flow_stores_tokens_only(hass):
    flow = MoulinexConfigFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    with (
        patch(
            "custom_components.moulinex.config_flow.login",
            new_callable=AsyncMock,
            return_value=TOKENS,
        ),
        patch("custom_components.moulinex.config_flow.async_get_clientsession"),
    ):
        result = await flow.async_step_user(
            {
                "username": "test@example.com",
                "password": "secret",
                "region": "moulinex_fr",
            }
        )
    assert result["type"] == "create_entry"
    assert result["data"] == {"tokens": TOKENS.to_dict(), "region": "moulinex_fr"}


@pytest.mark.parametrize(
    "error,reason",
    [
        (MoulinexAuthenticationError("invalid"), "invalid_auth"),
        (MoulinexConnectionError("offline"), "cannot_connect"),
    ],
)
async def test_config_flow_errors(hass, error, reason):
    flow = MoulinexConfigFlow()
    flow.hass = hass
    flow.context = {"source": "user"}
    with (
        patch(
            "custom_components.moulinex.config_flow.login",
            new_callable=AsyncMock,
            side_effect=error,
        ),
        patch("custom_components.moulinex.config_flow.async_get_clientsession"),
    ):
        result = await flow.async_step_user(
            {
                "username": "test@example.com",
                "password": "secret",
                "region": "moulinex_fr",
            }
        )
    assert result["errors"] == {"base": reason}


async def test_real_ha_platforms(hass, entry, client):
    """Load actual sensor platforms and verify states through the HA state machine."""
    Path(hass.config.path("custom_components")).symlink_to(
        Path(__file__).resolve().parents[1] / "custom_components",
        target_is_directory=True,
    )
    loader.async_setup(hass)
    hass.config.skip_pip = True
    frame.async_setup(hass)
    device_registry.async_setup(hass)
    await area_registry.async_load(hass)
    await device_registry.async_load(hass)
    await entity_registry.async_load(hass)
    with (
        patch(
            "custom_components.moulinex.coordinator.MoulinexClient", return_value=client
        ),
        patch("custom_components.moulinex.coordinator.async_get_clientsession"),
    ):
        async with asyncio.timeout(15):
            assert await async_setup_component(hass, "moulinex", {})
            await hass.async_block_till_done()
        assert entry.state.value == "loaded"
        states = hass.states.async_all()
        assert len(states) == 17
        assert any(s.state == "2318" for s in states)
        assert any(s.state == "keep_warm" for s in states)
        assert any(s.domain == "binary_sensor" and s.state == "on" for s in states)
        registry = entity_registry.async_get(hass)
        registered = entity_registry.async_entries_for_config_entry(
            registry, entry.entry_id
        )
        assert {e.translation_key for e in registered} >= {
            "state",
            "connectivity",
            "cooking_event",
            "remaining_time",
            "estimated_end",
        }
        client.states[APPLIANCE.thing_uuid] = ApplianceState(
            shadow=ApplianceShadow(connected=False)
        )
        entry.runtime_data._handle_event(
            ApplianceUpdated(APPLIANCE, client.states[APPLIANCE.thing_uuid])
        )
        await hass.async_block_till_done()
        entity_ids = {e.translation_key: e.entity_id for e in registered}
        assert hass.states.get(entity_ids["state"]).state == "offline"
        assert all(
            hass.states.get(entity_ids[d.key]).state == "unknown"
            for d in SENSORS
            if d.key != "state"
        )
        assert hass.states.get(entity_ids["connectivity"]).state == "off"
        assert hass.states.get(entity_ids["cooking"]).state == "unknown"
        # A cloud outage remains distinct from an appliance being offline.
        client.connected = False
        entry.runtime_data.async_set_updated_data(None)
        await hass.async_block_till_done()
        assert all(s.state == "unavailable" for s in hass.states.async_all())
        # Back online, wait for a fresh report rather than restoring old cooking.
        client.connected = True
        client.states[APPLIANCE.thing_uuid] = ApplianceState(
            shadow=ApplianceShadow(connected=True)
        )
        entry.runtime_data.async_set_updated_data(None)
        await hass.async_block_till_done()
        assert hass.states.get(entity_ids["state"]).state == "unknown"
        assert hass.states.get(entity_ids["remaining_time"]).state == "unknown"
        assert await hass.config_entries.async_unload(entry.entry_id)
        client.disconnect.assert_awaited_once()


@pytest.mark.parametrize("same_account", [True, False])
async def test_reauthentication(hass, entry, same_account):
    flow = MoulinexConfigFlow()
    flow.hass = hass
    flow.handler = "moulinex"
    flow.context = {
        "source": "reauth",
        "entry_id": entry.entry_id,
        "unique_id": entry.unique_id,
    }
    tokens = (
        TOKENS
        if same_account
        else Tokens("access", "header.eyJzdWIiOiJvdGhlciJ9.signature", "refresh")
    )
    with (
        patch("custom_components.moulinex.config_flow.login", return_value=tokens),
        patch("custom_components.moulinex.config_flow.async_get_clientsession"),
        patch.object(ConfigEntries, "async_schedule_reload") as reload_entry,
    ):
        if same_account:
            result = await flow.async_step_reauth_confirm(
                {"username": "test@example.com", "password": "secret"}
            )
        else:
            with pytest.raises(AbortFlow) as abort:
                await flow.async_step_reauth_confirm(
                    {"username": "test@example.com", "password": "secret"}
                )
            assert abort.value.reason == "wrong_account"
            reload_entry.assert_not_called()
            return
    assert result["type"] == "abort"
    assert result["reason"] == (
        "reauth_successful" if same_account else "wrong_account"
    )
    assert reload_entry.call_count == int(same_account)


async def test_duplicate_account(hass, entry):
    flow = MoulinexConfigFlow()
    flow.hass = hass
    flow.handler = "moulinex"
    flow.context = {"source": "user"}
    with (
        patch("custom_components.moulinex.config_flow.login", return_value=TOKENS),
        patch("custom_components.moulinex.config_flow.async_get_clientsession"),
    ):
        with pytest.raises(AbortFlow) as abort:
            await flow.async_step_user(
                {
                    "username": "test@example.com",
                    "password": "secret",
                    "region": "moulinex_fr",
                }
            )
    assert abort.value.reason == "already_configured"
