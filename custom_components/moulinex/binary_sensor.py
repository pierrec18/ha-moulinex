"""Whether the appliance is connected to the cloud."""

from aiomoulinex import CookingState
from homeassistant.components.binary_sensor import (
    BinarySensorDeviceClass,
    BinarySensorEntity,
)

from .entity import MoulinexEntity, async_discover_appliances


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_discover_appliances(
        entry,
        async_add_entities,
        lambda appliance: [
            MoulinexConnectivity(entry.runtime_data, appliance),
            MoulinexCooking(entry.runtime_data, appliance),
        ],
    )


class MoulinexConnectivity(MoulinexEntity, BinarySensorEntity):
    """Cloud connectivity; remains readable when the robot is off."""

    _attr_device_class = BinarySensorDeviceClass.CONNECTIVITY

    def __init__(self, coordinator, appliance) -> None:
        super().__init__(coordinator, appliance, "connectivity")

    @property
    def is_on(self) -> bool | None:
        state = self.appliance_state
        return state.shadow.connected if state else None


class MoulinexCooking(MoulinexEntity, BinarySensorEntity):
    """Heating/cooking activity, excluding pause and keep-warm."""

    _attr_device_class = BinarySensorDeviceClass.RUNNING

    def __init__(self, coordinator, appliance) -> None:
        super().__init__(coordinator, appliance, "cooking")

    @property
    def available(self) -> bool:
        state = self.appliance_state
        return super().available and bool(state and state.shadow.connected)

    @property
    def is_on(self) -> bool | None:
        state = self.appliance_state
        if not state or not state.status or state.status.state is None:
            return None
        return state.status.state in {
            CookingState.WARMING,
            CookingState.COOKING,
            CookingState.DEPRESSURIZATION,
        }
