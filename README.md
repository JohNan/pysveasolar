# PySveaSolar

Async Python client for the Svea Solar REST and WebSocket APIs.

## Features

- Full v2 authentication (`v2/auth/login`, `v2/auth/refresh`) with `idToken`, `X-Device-Id`, and locked automatic 401 refresh-and-retry
- Typed frozen dataclasses and `StrEnum` models with resilient `from_dict` parsing
- Locations, solar assets, home badges (`v2/home`), and live power flow (`v1/live-data/power-flow`)
- Batteries (`v7/battery/{id}` details, forecast, measurements, mode control)
- Electric vehicles (`v2/electric-vehicle/{id}` details, start/stop charging, smart charging policy)
- EV chargers (`v1/ev-charger/{id}/details`)
- Heat pumps (`v1/heat-pump/{id}` details, target temperature, spot-price control settings)
- Spot prices, monthly peak fees, economy summary, energy invoices, performance overview/details/breakdown/time-series
- Server-push WebSockets (`v2/home/ws`, `v1/live-data/power-flow/ws`, `v2/electric-vehicle/{id}/ws`, `v1/ws/shared-assets`)

## Installation

```bash
uv add pysveasolar
```

or

```bash
pip install pysveasolar
```

## Development

```bash
uv sync --dev
mise run check
```

## Disclaimer

This client is not officially supported by Svea Solar.
