# Moulinex for Home Assistant

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="custom_components/moulinex/brand/dark_logo.png">
  <img alt="Moulinex" src="custom_components/moulinex/brand/logo.png" width="240">
</picture>

[![Tests](https://github.com/pierrec18/ha-moulinex/actions/workflows/tests.yml/badge.svg)](https://github.com/pierrec18/ha-moulinex/actions/workflows/tests.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

English · [Français](docs/README.fr.md) · [Installation via OpenClaw (FR)](docs/openclaw-install.fr.md)

Follow your Wi-Fi Moulinex Companion's cooking state in Home Assistant: recipe,
program, current step, target temperature and remaining time. Includes an optional
dashboard card and cooking events for your own notifications and automations.
Powered by [aiomoulinex](https://github.com/piitaya/python-moulinex).

**Experimental, unofficial and read-only.** Requires the Groupe SEB cloud and an
appliance already linked to your Moulinex account. It cannot start, stop or adjust
cooking. This project is not affiliated with Moulinex, Tefal, Vorwerk or Groupe SEB.
It is a custom integration, not an official Home Assistant integration.

## Compatibility

- Target and tested version: **Home Assistant 2026.11.3 / Python 3.14**.
- Appliance must support **Wi-Fi** and be linked to the account in its brand's app.
- One cloud connection per account; all supported appliances on that account are
  discovered automatically. Multiple accounts may be configured separately.
- France/Moulinex is the hardware-tested region. Other regions exposed by the
  library are selectable but have not been tested by this project.

| Appliance | Validation in this project |
| --- | --- |
| i-Companion Touch / Touch Pro (`APPLIANCE_1091`) | Login, cloud connection, shadow and keep-warm cooking report confirmed |
| Other Wi-Fi Companion models | May work through the library; not hardware-tested here |
| Wi-Fi Cookeo models | Library-supported; not hardware-tested by this integration |
| Bluetooth-only Companion / Cookeo Connect | Not supported |

Recipe transitions, notifications, optional fields and other cooking modes are
covered by simulated tests; they still need full-cycle hardware validation.
The dashboard card has automated behavior tests and a standalone demo; its
rendering has not yet been visually verified in a running HA frontend.

## Install

### Home Assistant Marketplace

For Home Assistant 2026.11+, use **Settings → Marketplace**, add this repository
as a custom repository of type **Integration**, and install it:

```text
https://github.com/pierrec18/ha-moulinex
```

Restart Home Assistant, then follow [Account setup](#account-setup).
The project is not listed in the default catalog. On these HA versions the
Marketplace replaces the HACS custom integration; do not install HACS to use this
project. Older HA releases are not validated.
See the [official repository structure documentation](https://contributors.home-assistant.io/marketplace/reference/repository-structure/).

**The Marketplace installs the backend only.** The optional card and blueprint
below must be installed separately, or use the manual bundle for all files.

### Manual bundle

1. Download `moulinex-0.2.2.zip` from the
   [v0.2.2 release](https://github.com/pierrec18/ha-moulinex/releases/tag/v0.2.2).
2. Extract into your Home Assistant **configuration directory**. On HA OS it is
   usually `/config`; on Container use the host directory mounted there. Merge
   folders and keep unrelated files. The backend must end up at
   `/config/custom_components/moulinex/manifest.json`, not an extra nested folder.
3. Restart Home Assistant. Python dependencies are installed automatically by HA.
4. Configure the account. Register the optional card resource separately.

If installing from a source download, copy `custom_components/moulinex` into your
configuration's `custom_components` directory. Do not copy `.env` or `.venv`.

## Account setup

Go to **Settings → Devices & services → Add integration → Moulinex**. Enter the
email/password used in the Moulinex app, and choose your brand/country (for example
**Moulinex (FR)**). No YAML configuration or local MQTT broker is required.

The integration exchanges the password for tokens and stores the tokens in HA's
config-entry storage, **without storing the password**. Tokens renew automatically.
If authentication expires, use the reauthentication flow presented by HA.
Treat HA backups as sensitive because they may include these tokens.

An appliance can be discovered while off. Turn it on and connect it to Wi-Fi to
receive cooking values. Unknown optional fields are left unknown; cooking values
remain available when the appliance is disconnected: cooking state becomes
`offline` ("Off or disconnected"), connectivity is off, and cooking values are
cleared to unknown rather than showing stale data or zeroes. Cooking activity
also becomes unknown: Wi-Fi disconnection does not prove that cooking stopped.
Before a first report, state remains unknown rather than guessing the robot is off.
All entities become unavailable when the cloud connection is lost; reconnection
is automatic. A power-off and a Wi-Fi outage cannot be distinguished by this API.

## Entities

| Entity | Meaning |
| --- | --- |
| Cooking state / mode / program | Reported phase, cooking mode and translated known program |
| Remaining / elapsed time | Last reported duration, in seconds |
| Program duration | Requested duration in seconds |
| Target temperature | Program setpoint in °C; **not measured bowl temperature** |
| Phase progress | Reported percentage during warming/depressurization, when applicable |
| Recipe / step | Recipe title and step number, starting at 1, when reported |
| Program started | Start timestamp reported by the appliance |
| Estimated phase end | Reception time plus remaining time, during cooking or keep-warm |
| Appliance message / error | Reported notification or error code, not invented message text |
| Connectivity | Whether the appliance is connected to its cloud |
| Cooking | Warming, cooking or depressurizing; false while paused or keeping warm |
| Cooking event | Latest live transition, with recipe/step information when available |

Firmware appears on the device page when reported. Newly linked appliances are
added when the library discovers them. Unlinked devices remain unavailable and
can be removed manually. Downloadable diagnostics include only connection, model,
firmware and normalized-state information, excluding identifiers and credentials.

## Standard Home Assistant card

For a standard HA display, use the built-in **Entities** card. Add it to the
**Kitchen** section/view of your existing dashboard, with the appliance's real
entity IDs for connectivity, cooking state, program, remaining time, target
temperature, recipe, step and estimated phase end. See
[examples/native-card.yaml](examples/native-card.yaml); replace its example IDs
with the actual IDs from your entity registry. No custom card or JavaScript
resource is required. The OpenClaw guide follows this approach and does not create
a separate dashboard. If a Companion card already exists there, update it instead
of adding a duplicate.

## Optional custom Companion card

Download `moulinex-companion-card.js` from the release, or use the copy under `www/`
in the bundle. Place it at `/config/www/moulinex-companion-card.js`.

1. In **Settings → Dashboards → Resources**, add
   `/local/moulinex-companion-card.js?v=0.2.2` as a **JavaScript module**. Enable
   Advanced mode in your profile if the Resources menu is hidden.
2. Refresh the browser, edit your dashboard and add **Moulinex Companion**.
3. Choose the appliance and optional card title in its visual editor, or use:

```yaml
type: custom:moulinex-companion-card
name: My Companion
```

The first Moulinex device is selected automatically. With several appliances,
choose one in the editor. Entity IDs are found through the HA entity registry,
so customized names are supported. Refresh the page after renaming an entity ID.
For YAML-managed dashboard resources, declare the same URL with `type: module`.

The card shows the recipe, step, target temperature and an **estimated countdown**.
The countdown freezes while paused. Estimated end is for the current phase,
including keep-warm, **not the whole recipe**; it is unknown during warming, pause,
or when no positive remaining duration is available. The ring shows progress only
when sufficient data exists. The card supports French/English and light/dark HA
themes without external JavaScript dependencies.

Open [the standalone demo](examples/card-preview.html) locally to see its simulated
states. These examples do not contain real account data.

## Optional cooking notifications

Copy `blueprints/automation/moulinex/phase_finished.yaml` into that same path under
HA's configuration directory (included in the manual bundle). Go to
**Settings → Automations & scenes → Blueprints**, reload blueprints if needed,
and create an automation from **Moulinex — phase de cuisson terminée**. Select the
robot's cooking-event entity and your desired actions. By default it creates a
persistent HA notification; replace it with a mobile notification or announcement.
The blueprint UI is currently in French.

Available event types: `started`, `paused`, `resumed`, `finished`, `step_changed`,
`notification`, `error`. They are available on an event entity and as live events
on the `moulinex_cooking_event` bus, with `entity_id`, `type`, `recipe`, `step`,
`state`, `notification` and `error` fields. Missing optional fields are `null`.

`finished` means a cooking **phase** changed to done or keep-warm. A later
keep-warm → done transition does not repeat it. It may be a recipe step rather
than completion of the whole recipe. Initial reports and the first report after a
cloud reconnect or power-off establish a baseline and do not replay old events.
Use the event bus for notifications so restoring an unavailable entity cannot
replay its historical event. Example (replace the entity ID):

```yaml
alias: Companion phase finished
triggers:
  - trigger: event
    event_type: moulinex_cooking_event
    event_data:
      entity_id: event.my_companion_cooking_event
      type: finished
actions:
  - action: persistent_notification.create
    data:
      title: Cooking phase finished
      message: "{{ trigger.event.data.recipe or 'Your program' }} is ready for the next step."
```

## Troubleshooting

| Problem | Check |
| --- | --- |
| Integration not found | Folder is exactly `custom_components/moulinex`; restart HA and inspect logs for dependency errors |
| Login rejected | Same credentials and region as the appliance app; verified account; complete any account action in the app |
| State is "Off or disconnected", cooking values unknown | Robot is off or its Wi-Fi is disconnected; turn it on/connect it and wait for a fresh report |
| All entities unavailable | Cloud connection/authentication is lost, or appliance is unlinked; check the integration and logs |
| Some recipe or timing values unknown | Appliance has not reported that field in this phase; not every field exists in every mode |
| Custom element not found | JS file and module resource URL are correct; refresh the browser/cache |
| Card cannot find the robot | Backend is configured; chosen device is correct; refresh after registry changes |
| No finish notification | Configure an automation; only a new observed transition triggers it, never a historical state |
| Reauthentication requested | Reconnect the original account using HA's reauthentication UI |

Report problems in [GitHub issues](https://github.com/pierrec18/ha-moulinex/issues)
with appliance model, HA/integration versions, reproduction steps and redacted
logs. Do not post passwords, tokens, `.env`, account email, appliance UUIDs or raw
cloud captures. Library/API issues may belong to
[aiomoulinex](https://github.com/piitaya/python-moulinex/issues).

## Update or remove

Update through the Marketplace, or replace only `custom_components/moulinex` from
a newer release, then restart HA. For manual card updates replace its JS file and
update the `?v=` resource suffix. Update blueprint files separately.

To remove, delete the Moulinex config entry in Devices & services, remove its
cards/resources/automations as desired, then uninstall the custom integration
through the Marketplace or remove its folder and restart. Unrelated dashboards
and automations are not modified by the integration.

## Development and credits

See [CONTRIBUTING.md](CONTRIBUTING.md) for reproducible setup and offline tests.
The optional local probe uses an ignored `.env`; credentials never belong in the
repository or release bundle. Tests do not require a Moulinex account.

Built on [aiomoulinex](https://github.com/piitaya/python-moulinex) by piitaya.
Feature design was informed by [ha-cookeo](https://github.com/piitaya/ha-cookeo) and
[thermomix-ha](https://github.com/surfingbytes/thermomix-ha); this repository has its
own implementation. See [design notes](docs/inspirations.md),
[release notes](CHANGELOG.md) and the [MIT license](LICENSE).
The bundled wordmark is a Moulinex trademark; see [artwork attribution](docs/branding.md).
