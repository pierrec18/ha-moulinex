"""Cooking transitions for automations, without replaying old cloud states."""

from aiomoulinex import (
    ApplianceRemoved,
    ApplianceUpdated,
    AuthenticationFailed,
    ConnectionLost,
    ConnectionRestored,
    CookingState,
    CookingStatus,
)
from homeassistant.components.event import EventEntity
from homeassistant.core import callback

from .entity import MoulinexEntity, async_discover_appliances

EVENT_TYPES = [
    "started",
    "paused",
    "resumed",
    "finished",
    "step_changed",
    "notification",
    "error",
]
ACTIVE = {CookingState.WARMING, CookingState.COOKING, CookingState.DEPRESSURIZATION}


def cooking_events(previous: CookingStatus, current: CookingStatus) -> list[str]:
    """Detect meaningful transitions between two consecutive live reports."""
    events = []
    before, after = previous.state, current.state
    if after != before:
        if after == CookingState.COOKING:
            events.append("resumed" if before == CookingState.PAUSED else "started")
        elif after == CookingState.PAUSED and before in ACTIVE:
            events.append("paused")
        elif after in {CookingState.DONE, CookingState.KEEP_WARM} and before in {
            *ACTIVE,
            CookingState.PAUSED,
        }:
            events.append("finished")
    if current.step and previous.step and current.step != previous.step:
        events.append("step_changed")
    if (
        current.notification
        and current.notification.code
        and (
            not previous.notification
            or current.notification.code != previous.notification.code
        )
    ):
        events.append("notification")
    if current.error and current.error != previous.error:
        events.append("error")
    return events


async def async_setup_entry(hass, entry, async_add_entities) -> None:
    async_discover_appliances(
        entry,
        async_add_entities,
        lambda appliance: [MoulinexCookingEvent(entry.runtime_data, appliance)],
    )


class MoulinexCookingEvent(MoulinexEntity, EventEntity):
    """An event entity with a fresh baseline after disconnects or power-off."""

    _attr_event_types = EVENT_TYPES

    def __init__(self, coordinator, appliance) -> None:
        super().__init__(coordinator, appliance, "cooking_event")
        self._previous = None

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        state = self.appliance_state
        if self.coordinator.client.connected and state and state.shadow.connected:
            self._previous = state.status
        self.async_on_remove(self.coordinator.client.add_listener(self._handle_event))

    @callback
    def _handle_event(self, event) -> None:
        if isinstance(
            event, (ConnectionLost, ConnectionRestored, AuthenticationFailed)
        ):
            self._previous = None
            return
        if (
            isinstance(event, ApplianceRemoved)
            and event.appliance.thing_uuid == self.uid
        ):
            self._previous = None
            return
        if (
            not isinstance(event, ApplianceUpdated)
            or event.appliance.thing_uuid != self.uid
        ):
            return
        status = event.state.status if event.state.shadow.connected else None
        previous, self._previous = self._previous, status
        if not status or not previous:
            return
        data = {
            "recipe": status.recipe.title if status.recipe else None,
            "step": status.step.index + 1
            if status.step and status.step.index is not None
            else None,
            "state": status.state,
            "notification": status.notification.code if status.notification else None,
            "error": status.error,
        }
        for event_type in cooking_events(previous, status):
            self._trigger_event(event_type, data)
            self.async_write_ha_state()
            self.hass.bus.async_fire(
                "moulinex_cooking_event",
                {"entity_id": self.entity_id, "type": event_type, **data},
            )
