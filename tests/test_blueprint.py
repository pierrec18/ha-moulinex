"""Validate the distributed blueprint with Home Assistant's own parsers."""

from pathlib import Path

from homeassistant.components.automation.config import AUTOMATION_BLUEPRINT_SCHEMA
from homeassistant.components.blueprint.models import Blueprint, BlueprintInputs
from homeassistant.util.yaml import load_yaml_dict


def test_notification_blueprint():
    path = (
        Path(__file__).resolve().parents[1]
        / "blueprints/automation/moulinex/phase_finished.yaml"
    )
    blueprint = Blueprint(
        load_yaml_dict(str(path)),
        schema=AUTOMATION_BLUEPRINT_SCHEMA,
        expected_domain="automation",
    )
    inputs = BlueprintInputs(
        blueprint,
        {
            "use_blueprint": {
                "path": "moulinex/phase_finished.yaml",
                "input": {"cooking_event": "event.robot_cooking_event"},
            }
        },
    )
    inputs.validate()
    automation = inputs.async_substitute()
    assert automation["triggers"][0]["event_data"] == {
        "entity_id": "event.robot_cooking_event",
        "type": "finished",
    }
    assert automation["actions"][0]["action"] == "persistent_notification.create"
