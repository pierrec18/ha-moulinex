# Brand artwork

The Moulinex wordmark is sourced from
[Moulinex Logo.svg on Wikimedia Commons](https://commons.wikimedia.org/wiki/File:Moulinex_Logo.svg),
revision dated 14 July 2012 (author: Moulinex; vector extraction credited on Commons).
The source is retained in `assets/branding/moulinex-wordmark.svg`.
Commons marks this text logo as public domain under `PD-textlogo`; the Moulinex
name and wordmark remain trademarks of their respective owner. They identify
the compatible appliance brand and do not imply affiliation or endorsement.
The project's MIT code license does not grant trademark rights.

The wordmark is rendered red on transparent for light themes, white on transparent
for dark themes, and white on a red rounded square for the integration icon.
These are vector compositions rendered to PNG, not AI-generated approximations.

`custom_components/moulinex/brand/` contains the icon at 256/512 px and the
landscape logo at 128/256 px high, with dark-theme logo variants. Home Assistant
uses the same red icon on both themes through its normal fallback behavior.
All six PNGs are bundled with the integration and its manual-install archive.

To regenerate (requires the `rsvg-convert` command from librsvg):

```bash
python3 scripts/generate_branding.py
```

See [Home Assistant branding documentation](https://developers.home-assistant.io/docs/creating_integration_brand/).
