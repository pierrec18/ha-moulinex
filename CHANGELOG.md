# Changelog

## 0.2.1

- Bundle local Moulinex brand artwork: square icon, landscape logo, high-resolution
  variants and a white logo for dark themes.
- Include brand PNGs in the manual-install archive as well as Marketplace installs.
- Document artwork provenance and trademark attribution.

## 0.2.0 — initial public release

- Read-only cloud monitoring through `aiomoulinex==0.1.4`.
- UI login, token renewal, reauthentication, and one connection per account.
- Automatic discovery of Wi-Fi Companion/Cookeo appliances.
- Cooking sensors, translated programs, target temperature, phase timing,
  connectivity, firmware information, and privacy-limited diagnostics.
- Cooking events with reconnect baselines and duplicate suppression.
- Optional Companion dashboard card with automatic entity discovery, visual
  editor, French/English labels, dark/light themes, and estimated countdown.
- Optional blueprint for notifications at the end of a cooking phase.
- French/English installation docs, OpenClaw guide, offline tests and CI.

Initial hardware validation covers a Companion Touch / Touch Pro reporting
keep-warm state. Full recipe transitions and optional fields still need hardware
validation. The card has automated behavior tests and a simulated preview;
its rendering has not yet been visually verified in a running HA frontend.

## 0.1.0 — local prototype

Initial authentication probe and basic Home Assistant sensor integration.
