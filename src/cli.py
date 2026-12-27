"""Command-line helper for manual testing against the Svea Solar API."""

from __future__ import annotations

import argparse
import asyncio
import logging
import ssl
from datetime import date

import aiohttp
import certifi

from pysveasolar.api import SveaSolarAPI
from pysveasolar.token_managers.filesystem import TokenManagerFileSystem

logging.basicConfig(level=logging.INFO)


async def main() -> None:
    """Run CLI subcommand."""
    parser = argparse.ArgumentParser(description="Svea Solar API CLI")
    subparsers = parser.add_subparsers(dest="cmd", required=True)

    login_parser = subparsers.add_parser("login")
    login_parser.add_argument("-u", dest="username", required=True)
    login_parser.add_argument("-p", dest="password", required=True)

    subparsers.add_parser("user")
    subparsers.add_parser("system")
    subparsers.add_parser("badges")
    subparsers.add_parser("power-flow")
    subparsers.add_parser("spot-prices")
    subparsers.add_parser("economy")

    battery_parser = subparsers.add_parser("battery")
    battery_parser.add_argument("-id", dest="battery_id", required=True)

    ev_parser = subparsers.add_parser("ev")
    ev_parser.add_argument("-id", dest="ev_id", required=True)

    charger_parser = subparsers.add_parser("charger")
    charger_parser.add_argument("-id", dest="charger_id", required=True)

    hp_parser = subparsers.add_parser("heat-pump")
    hp_parser.add_argument("-id", dest="heat_pump_id", required=True)

    peak_parser = subparsers.add_parser("peak-fee")
    peak_parser.add_argument("-id", dest="location_id", required=True)
    peak_parser.add_argument(
        "--date",
        dest="month_date",
        default=date.today().replace(day=1).isoformat(),
    )

    ws_parser = subparsers.add_parser("ws")
    ws_sub = ws_parser.add_subparsers(dest="stream", required=True)
    ws_sub.add_parser("badges")
    ws_sub.add_parser("power-flow")
    ws_sub.add_parser("shared-assets")
    ws_ev = ws_sub.add_parser("ev")
    ws_ev.add_argument("-id", dest="ev_id", required=True)

    args = parser.parse_args()

    ssl_context = ssl.create_default_context(cafile=certifi.where())
    connector = aiohttp.TCPConnector(ssl=ssl_context)
    token_manager = TokenManagerFileSystem()

    async with aiohttp.ClientSession(connector=connector) as session:
        api = SveaSolarAPI(session, token_manager)
        if args.cmd == "login":
            await api.async_login(args.username, args.password)
            print("Logged in successfully")
            return

        try:
            token_manager.load()
        except FileNotFoundError:
            print("Run 'login' first to store credentials")
            return

        if args.cmd == "user":
            print(await api.async_get_user())
        elif args.cmd == "system":
            print(await api.async_get_my_system())
        elif args.cmd == "badges":
            print(await api.async_get_home_badges())
        elif args.cmd == "power-flow":
            print(await api.async_get_live_power_flow())
        elif args.cmd == "spot-prices":
            print(await api.async_get_spot_prices())
        elif args.cmd == "economy":
            print(await api.async_get_economy())
        elif args.cmd == "battery":
            print(await api.async_get_battery(args.battery_id))
        elif args.cmd == "ev":
            print(await api.async_get_ev_details(args.ev_id))
        elif args.cmd == "charger":
            print(await api.async_get_ev_charger_details(args.charger_id))
        elif args.cmd == "heat-pump":
            print(await api.async_get_heat_pump(args.heat_pump_id))
        elif args.cmd == "peak-fee":
            print(await api.async_get_peak_fee(args.location_id, args.month_date))
        elif args.cmd == "ws":
            if args.stream == "badges":
                await api.async_listen_home_badges(
                    data_callback=lambda msg: print(f"BadgesUpdated: {msg}"),
                    keep_alive_callback=lambda msg: print(f"KeepAlive: {msg.time}"),
                )
            elif args.stream == "power-flow":
                await api.async_listen_live_power_flow(
                    data_callback=lambda msg: print(f"LiveData: {msg}"),
                    keep_alive_callback=lambda msg: print(f"KeepAlive: {msg.time}"),
                )
            elif args.stream == "shared-assets":
                await api.async_listen_shared_assets(
                    data_callback=lambda msg: print(f"SharedAssetsUpdated: {msg}"),
                    keep_alive_callback=lambda msg: print(f"KeepAlive: {msg.time}"),
                )
            elif args.stream == "ev":
                await api.async_listen_ev_details(
                    args.ev_id,
                    data_callback=lambda msg: print(f"VehicleDetailsUpdated: {msg}"),
                    keep_alive_callback=lambda msg: print(f"KeepAlive: {msg.time}"),
                )


if __name__ == "__main__":
    asyncio.run(main())
