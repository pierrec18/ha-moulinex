"""Shared entity and appliance discovery helpers."""

from collections.abc import Callable

from aiomoulinex import Appliance, ApplianceAdded, Event
from homeassistant.core import callback
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import MoulinexCoordinator


@callback
def async_discover_appliances(entry, async_add_entities, factory: Callable) -> None:
    """Add current and newly linked appliances exactly once per platform."""
    client = entry.runtime_data.client
    known: set[str] = set()

    @callback
    def add(appliance: Appliance) -> None:
        if appliance.thing_uuid not in known:
            known.add(appliance.thing_uuid)
            async_add_entities(factory(appliance))

    @callback
    def on_event(event: Event) -> None:
        if isinstance(event, ApplianceAdded):
            add(event.appliance)

    entry.async_on_unload(client.add_listener(on_event))
    for appliance in client.appliances.values():
        add(appliance)


class MoulinexEntity(CoordinatorEntity[MoulinexCoordinator]):
    """Entity attached to one cloud appliance."""

    _attr_has_entity_name = True

    def __init__(self, coordinator, appliance: Appliance, key: str) -> None:
        super().__init__(coordinator)
        self.appliance = appliance
        self.uid = appliance.thing_uuid
        self._attr_unique_id = f"{self.uid}_{key}"
        self._attr_translation_key = key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, self.uid)},
            manufacturer="Moulinex",
            model=appliance.model,
            name=appliance.name,
        )

    @property
    def appliance_state(self):
        return self.coordinator.client.states.get(self.uid)

    @property
    def device_info(self):
        info = dict(self._attr_device_info)
        state = self.appliance_state
        if state and state.shadow.firmware.ui_version:
            info["sw_version"] = state.shadow.firmware.ui_version
        return info

    @property
    def available(self) -> bool:
        client = self.coordinator.client
        return client.connected and self.uid in client.appliances
