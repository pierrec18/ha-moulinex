"""Read-only cooking sensors, updated by MQTT pushes."""

from collections.abc import Callable
from dataclasses import dataclass, replace
from datetime import timedelta
from typing import Any

from aiomoulinex import CookingMode, CookingState, CookingStatus
from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorEntityDescription,
)
from homeassistant.const import PERCENTAGE, UnitOfTemperature, UnitOfTime

from .entity import MoulinexEntity, async_discover_appliances


@dataclass(frozen=True, kw_only=True)
class MoulinexSensorDescription(SensorEntityDescription):
    """A value extracted from a cooking status."""

    value_fn: Callable[[CookingStatus], Any]


SENSORS = (
    MoulinexSensorDescription(
        key="state",
        device_class=SensorDeviceClass.ENUM,
        options=["offline", *[s.value for s in CookingState]],
        value_fn=lambda s: s.state,
    ),
    MoulinexSensorDescription(
        key="mode",
        device_class=SensorDeviceClass.ENUM,
        options=[m.value for m in CookingMode],
        value_fn=lambda s: s.mode,
    ),
    MoulinexSensorDescription(key="program", value_fn=lambda s: None),
    MoulinexSensorDescription(
        key="remaining_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda s: s.remaining_time,
    ),
    MoulinexSensorDescription(
        key="elapsed_time",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda s: s.elapsed_time,
    ),
    MoulinexSensorDescription(
        key="duration",
        device_class=SensorDeviceClass.DURATION,
        native_unit_of_measurement=UnitOfTime.SECONDS,
        value_fn=lambda s: s.duration,
    ),
    MoulinexSensorDescription(
        key="temperature",
        device_class=SensorDeviceClass.TEMPERATURE,
        native_unit_of_measurement=UnitOfTemperature.CELSIUS,
        value_fn=lambda s: s.temperature,
    ),
    MoulinexSensorDescription(
        key="phase_progress",
        native_unit_of_measurement=PERCENTAGE,
        value_fn=lambda s: s.phase_progress,
    ),
    MoulinexSensorDescription(
        key="recipe",
        value_fn=lambda s: s.recipe.title if s.recipe else None,
    ),
    MoulinexSensorDescription(
        key="step",
        value_fn=lambda s: (
            s.step.index + 1 if s.step and s.step.index is not None else None
        ),
    ),
    MoulinexSensorDescription(key="error", value_fn=lambda s: s.error),
    MoulinexSensorDescription(
        key="operation_start",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda s: s.operation_start,
    ),
    MoulinexSensorDescription(
        key="estimated_end",
        device_class=SensorDeviceClass.TIMESTAMP,
        value_fn=lambda s: (
            s.received_at + timedelta(seconds=s.remaining_time)
            if s.state in {CookingState.COOKING, CookingState.KEEP_WARM}
            and s.remaining_time is not None
            and s.remaining_time > 0
            else None
        ),
    ),
    MoulinexSensorDescription(
        key="notification",
        value_fn=lambda s: s.notification.code if s.notification else None,
    ),
)


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_discover_appliances(
        entry,
        async_add_entities,
        lambda appliance: [
            MoulinexSensor(entry.runtime_data, appliance, description)
            for description in SENSORS
        ],
    )


class MoulinexSensor(MoulinexEntity, SensorEntity):
    """A sampled cooking value; unknown values are never replaced with zero."""

    entity_description: MoulinexSensorDescription

    def __init__(self, coordinator, appliance, description) -> None:
        super().__init__(coordinator, appliance, description.key)
        if description.key == "program":
            description = replace(
                description,
                device_class=SensorDeviceClass.ENUM,
                options=list(appliance.programs),
            )
        self.entity_description = description
        self._attr_translation_key = description.key

    @property
    def native_value(self):
        state = self.appliance_state
        if not state:
            return None
        if state.shadow.connected is False and self.entity_description.key == "state":
            return "offline"
        if state.shadow.connected is not True or not (status := state.status):
            return None
        if self.entity_description.key == "program":
            return self.appliance.program(status)
        value = self.entity_description.value_fn(status)
        # HA limits state strings to 255 characters (recipe titles are cloud data).
        return value[:255] if isinstance(value, str) else value

    @property
    def extra_state_attributes(self):
        state = self.appliance_state
        if not state or state.shadow.connected is not True:
            return None
        if self.entity_description.key == "state" and state and state.status:
            return {
                "raw_state": state.status.raw_state,
                "received_at": state.status.received_at.isoformat(),
            }
        if self.entity_description.key == "notification" and state and state.status:
            notification = state.status.notification
            return {"severity": notification.severity} if notification else None
        if self.entity_description.key == "program" and state and state.status:
            return {"raw_program": state.status.program_key}
        return None
