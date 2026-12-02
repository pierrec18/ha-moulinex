"""Cooking transitions, timestamps and privacy boundaries."""

import json
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest
from aiomoulinex import (
    Appliance,
    ApplianceShadow,
    ApplianceState,
    ApplianceUpdated,
    ConnectionLost,
    ConnectionRestored,
    CookingStatus,
    Firmware,
    MoulinexConnectionError,
    Notification,
    Recipe,
    Step,
)

from custom_components.moulinex.binary_sensor import MoulinexCooking
from custom_components.moulinex.diagnostics import async_get_config_entry_diagnostics
from custom_components.moulinex.event import MoulinexCookingEvent, cooking_events
from custom_components.moulinex.sensor import SENSORS, MoulinexSensor

NOW = datetime(2026, 11, 30, 20, 0, tzinfo=UTC)
APPLIANCE = Appliance(
    "Private name", "companion", "private-device-id", domain="PRO_COM"
)


def status(state, **kwargs):
    return CookingStatus(received_at=NOW, raw_state=state, **kwargs)


@pytest.mark.parametrize(
    "before,after,expected",
    [
        ("ready", "cooking", ["started"]),
        ("cooking", "paused", ["paused"]),
        ("paused", "cooking", ["resumed"]),
        ("cooking", "done", ["finished"]),
        ("cooking", "keepWarm", ["finished"]),
        ("keepWarm", "done", []),
        ("done", "done", []),
        ("cooking", "stopped", []),
        ("ready", "done", []),
    ],
)
def test_transitions(before, after, expected):
    assert cooking_events(status(before), status(after)) == expected


def test_step_messages_and_error_deduplication():
    before = status("cooking", step=Step(index=0))
    after = status(
        "cooking",
        step=Step(index=1),
        notification=Notification(code="ADD_INGREDIENT"),
        error="E1",
    )
    assert cooking_events(before, after) == ["step_changed", "notification", "error"]
    assert cooking_events(after, after) == []
    assert (
        cooking_events(
            after,
            replace(
                after, notification=Notification(code="ADD_INGREDIENT", time_to_live=2)
            ),
        )
        == []
    )


@pytest.mark.parametrize(
    "state,remaining,expected",
    [
        ("cooking", 120, NOW + timedelta(seconds=120)),
        ("keepWarm", 120, NOW + timedelta(seconds=120)),
        ("paused", 120, None),
        ("warming", 120, None),
        ("done", 0, None),
        ("cooking", -1, None),
        ("cooking", None, None),
    ],
)
def test_estimated_end(state, remaining, expected):
    description = next(d for d in SENSORS if d.key == "estimated_end")
    assert description.value_fn(status(state, remaining_time=remaining)) == expected


def test_program_translation_and_firmware():
    client = SimpleNamespace(
        connected=True,
        appliances={APPLIANCE.thing_uuid: APPLIANCE},
        states={
            APPLIANCE.thing_uuid: ApplianceState(
                shadow=ApplianceShadow(
                    connected=True, firmware=Firmware(ui_version="1.2.3")
                ),
                status=status("cooking", program_key="PROGRAM_000013"),
            )
        },
    )
    sensor = MoulinexSensor(
        SimpleNamespace(client=client),
        APPLIANCE,
        next(d for d in SENSORS if d.key == "program"),
    )
    assert sensor.native_value == "manual"
    assert "manual" in sensor.entity_description.options
    assert sensor.device_info["sw_version"] == "1.2.3"


@pytest.mark.parametrize("connected", [False, None])
def test_missing_connection_never_exposes_cached_cooking(connected):
    cached = status(
        "cooking",
        remaining_time=120,
        temperature=95,
        recipe=Recipe(title="Old recipe"),
        program_key="PROGRAM_000013",
    )
    client = SimpleNamespace(
        connected=True,
        appliances={APPLIANCE.thing_uuid: APPLIANCE},
        states={
            APPLIANCE.thing_uuid: ApplianceState(
                shadow=ApplianceShadow(connected=connected),
                status=cached,
            )
        },
    )
    coordinator = SimpleNamespace(client=client)
    for description in SENSORS:
        sensor = MoulinexSensor(coordinator, APPLIANCE, description)
        assert sensor.available
        expected = (
            "offline" if description.key == "state" and connected is False else None
        )
        assert sensor.native_value == expected
        assert sensor.extra_state_attributes is None
    cooking = MoulinexCooking(coordinator, APPLIANCE)
    assert cooking.available
    assert cooking.is_on is None  # Disconnected does not prove cooking has stopped.


def test_no_report_is_unknown_not_offline():
    client = SimpleNamespace(
        connected=True,
        appliances={APPLIANCE.thing_uuid: APPLIANCE},
        states={},
    )
    sensor = MoulinexSensor(SimpleNamespace(client=client), APPLIANCE, SENSORS[0])
    assert sensor.available
    assert sensor.native_value is None


def test_event_baseline_and_reconnections():
    coordinator = SimpleNamespace(client=SimpleNamespace())
    entity = MoulinexCookingEvent(coordinator, APPLIANCE)
    entity.hass = SimpleNamespace(bus=SimpleNamespace(async_fire=MagicMock()))
    entity.entity_id = "event.robot_cooking_event"
    entity._trigger_event = MagicMock()
    entity.async_write_ha_state = MagicMock()

    def report(value, connected=True):
        entity._handle_event(
            ApplianceUpdated(
                APPLIANCE,
                ApplianceState(
                    status=value, shadow=ApplianceShadow(connected=connected)
                ),
            )
        )

    # First report is a baseline, even if it says done.
    report(status("done"))
    entity._trigger_event.assert_not_called()
    report(status("cooking"))
    report(status("done"))
    report(status("done"))
    assert [c.args[0] for c in entity._trigger_event.call_args_list] == [
        "started",
        "finished",
    ]
    assert entity.hass.bus.async_fire.call_args.args[1]["type"] == "finished"
    entity._handle_event(ConnectionLost(MoulinexConnectionError("offline")))
    entity._handle_event(ConnectionRestored())
    report(status("done"))
    assert entity._trigger_event.call_count == 2
    report(None, connected=False)
    report(status("done"))
    assert entity._trigger_event.call_count == 2


async def test_diagnostics_exclude_private_data():
    client = SimpleNamespace(
        connected=True,
        appliances={APPLIANCE.thing_uuid: APPLIANCE},
        states={
            APPLIANCE.thing_uuid: ApplianceState(
                status=status("cooking", recipe=Recipe(title="private-recipe")),
                shadow=ApplianceShadow(connected=True),
            )
        },
    )
    entry = SimpleNamespace(
        runtime_data=SimpleNamespace(client=client),
        data={"tokens": "private-token", "username": "private-email"},
    )
    data = await async_get_config_entry_diagnostics(None, entry)
    encoded = json.dumps(data)
    assert "private" not in encoded.lower()
    assert "tokens" not in encoded
    assert data["appliances"][0]["state"] == "cooking"
