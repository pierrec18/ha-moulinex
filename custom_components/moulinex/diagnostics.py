"""Minimal diagnostics that never include account or appliance identifiers."""


async def async_get_config_entry_diagnostics(hass, entry):
    client = entry.runtime_data.client
    return {
        "cloud_connected": client.connected,
        "appliances": [
            {
                "model": appliance.model,
                "catalog_id": appliance.catalog_id,
                "domain": appliance.domain,
                "connected": state.shadow.connected if state else None,
                "firmware": state.shadow.firmware.ui_version if state else None,
                "status_received": bool(state and state.status),
                "state": state.status.state if state and state.status else None,
            }
            for uid, appliance in client.appliances.items()
            for state in [client.states.get(uid)]
        ],
    }
