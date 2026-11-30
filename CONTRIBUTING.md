# Contributing

Issues and pull requests are welcome. This is an experimental, unofficial
integration. Please describe your appliance model, Home Assistant version,
integration version, and what you expected versus what happened.

Never include your `.env`, passwords, OAuth tokens, Home Assistant tokens,
appliance UUIDs, account email, or raw cloud messages. Download the integration's
diagnostics from its HA device/integration page and review them before sharing.
For `aiomoulinex` protocol/model parsing issues, check
[the upstream library](https://github.com/piitaya/python-moulinex/issues) first.

## Development

Use Python 3.14, Node.js 22+ and [uv](https://docs.astral.sh/uv/).

```bash
uv sync --frozen
uv run ruff check custom_components scripts tests
uv run ruff format --check custom_components scripts tests
uv run pytest -q
node --test tests/card.test.cjs
uv run python scripts/package.py
```

Tests run without a Moulinex account. For an optional live read-only check, copy
`.env.example` to `.env`, enter your own account details, then run
`uv run python scripts/probe.py`. Do not commit the file or a cloud capture.

Keep the supported hardware table and validation limits accurate. Do not infer
sensor values or claim remote-control support when the library does not expose it.
When changing public behavior, update English/French docs, translations and
the changelog. Dashboard assets and blueprints are installed separately from
the backend integration when using the Marketplace.
