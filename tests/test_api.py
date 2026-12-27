"""Tests for SveaSolarAPI REST methods against API_REFERENCE.md fixtures."""

from __future__ import annotations

from datetime import date

import aiohttp
from helpers import FakeSveaServer, make_jwt, run_with_fake_server

from pysveasolar import (
    BatteryDetails,
    BatteryMode,
    BatteryServiceId,
    ClientConfig,
    EvChargerStatus,
    EvChargingStatus,
    EvReliabilityLevel,
    EvSmartChargingState,
    GridAreaCode,
    HeatPumpStatus,
    HomeBadgeType,
    PowerFlowNodeType,
    PowerFlowStatusType,
    SpotPriceStatus,
    SveaSolarAPI,
)
from pysveasolar.token_manager import InMemoryTokenManager


async def test_login_user_and_system() -> None:
    tm = InMemoryTokenManager(device_id="dev-1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add(
            "POST",
            "v2/auth/login",
            payload={
                "accessToken": make_jwt(),
                "refreshToken": "ref_1",
                "idToken": make_jwt(
                    extra={"custom:user-id": "usr_01J9X", "custom:role": "user"}
                ),
            },
        )
        fake.add(
            "GET",
            "v1/user",
            payload={
                "id": "usr_01J9X",
                "email": "anna@example.com",
                "firstName": "Anna",
                "lastName": "Andersson",
                "contracts": {"energy": True},
            },
        )
        fake.add(
            "GET",
            "v2/my-system",
            payload={
                "locations": [
                    {
                        "id": "loc_01J9X",
                        "name": "Home",
                        "solar": [
                            {
                                "id": "sol_01J9X",
                                "locationId": "loc_01J9X",
                                "active": True,
                                "role": "OWNER",
                                "systemPower": "10.4 kWp",
                            }
                        ],
                        "battery": {
                            "id": "bat_01J9X",
                            "locationId": "loc_01J9X",
                            "name": "Homevolt",
                            "role": "OWNER",
                        },
                        "heatPumps": [
                            {
                                "id": "hp_01J9X",
                                "locationId": "loc_01J9X",
                                "name": "NIBE S1255",
                                "isConnected": True,
                                "role": "OWNER",
                            }
                        ],
                        "evChargers": [
                            {
                                "id": "evc_01J9X",
                                "name": "Home Charger",
                                "isReachable": True,
                                "role": "OWNER",
                                "locationId": "loc_01J9X",
                                "status": "CHARGING",
                                "isPluggedIn": True,
                                "isCharging": True,
                                "chargeRate": 11.0,
                                "chargeRateLimit": 11.0,
                            }
                        ],
                    }
                ],
                "electricVehicles": [
                    {
                        "id": "veh_01J9X",
                        "name": "Polestar 2",
                        "isConnected": True,
                        "role": "OWNER",
                    }
                ],
                "evChargers": [],
            },
        )

        async with aiohttp.ClientSession() as session:
            api = SveaSolarAPI(session, tm, ClientConfig(base_url=fake.base_url))
            tokens = await api.async_login("anna@example.com", "secret")
            user = await api.async_get_user()
            system = await api.async_get_my_system()

        assert tokens.refresh_token == "ref_1"
        assert tm.user_id == "usr_01J9X"
        assert user.contracts.energy is True
        assert system.locations[0].battery is not None
        assert system.locations[0].battery.id == "bat_01J9X"
        assert system.locations[0].ev_chargers[0].charge_rate == 11.0
        assert system.electric_vehicles[0].name == "Polestar 2"

    await run_with_fake_server(_run)


async def test_badges_power_flow_and_locations() -> None:
    tm = InMemoryTokenManager(make_jwt(), "ref_1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add(
            "GET",
            "v2/home",
            payload=[
                {
                    "id": "bat_01J9X",
                    "title": "Homevolt",
                    "subtitle": "Charging",
                    "target": "bat_01J9X",
                    "image": None,
                    "type": "Battery",
                    "actionRequired": False,
                    "fill": 0.72,
                    "props": {"status": "Charging"},
                },
                {
                    "id": "future_01",
                    "title": "Future",
                    "type": "BrandNewDeviceType",
                    "actionRequired": False,
                },
            ],
        )
        fake.add(
            "GET",
            "v1/live-data/power-flow",
            payload=[
                {
                    "id": "loc_01J9X",
                    "name": "Home",
                    "city": "Stockholm",
                    "weather": {
                        "description": "clear sky",
                        "main": "Clear",
                        "icon": "01d",
                        "temperature": 18.4,
                    },
                    "powerFlow": {
                        "sources": [
                            {
                                "type": "Solar",
                                "value": 4.2,
                                "size": 0.7,
                                "unit": "kW",
                                "title": "Solar",
                            }
                        ],
                        "destinations": [
                            {
                                "type": "Home",
                                "value": 2.5,
                                "size": 0.42,
                                "unit": "kW",
                                "title": "Home",
                            },
                            {
                                "type": "EV",
                                "value": 1.7,
                                "size": 0.28,
                                "unit": "kW",
                                "title": "EV",
                            },
                        ],
                    },
                    "status": {"type": "Optimised", "name": "Optimized"},
                    "websocketSupported": True,
                }
            ],
        )
        fake.add(
            "GET",
            "v1/location/all",
            payload=[
                {
                    "id": "loc_01J9X",
                    "displayName": "Home",
                    "metadata": {"gridAreaCode": "SE3"},
                }
            ],
        )
        fake.add(
            "GET",
            "v1/assets/solar/sol_01J9X",
            payload={
                "id": "sol_01J9X",
                "locationId": "loc_01J9X",
                "location": {"id": "loc_01J9X", "name": "Home"},
                "active": True,
                "hasStorage": True,
                "installedPeakPower": 10.4,
                "inverters": [{"brand": "SolarEdge", "description": "SE10K"}],
                "panels": [{"count": 26, "description": "400W"}],
                "status": "active",
            },
        )

        async with aiohttp.ClientSession() as session:
            api = SveaSolarAPI(session, tm, ClientConfig(base_url=fake.base_url))
            badges = await api.async_get_home_badges()
            flows = await api.async_get_live_power_flow()
            locs = await api.async_get_locations()
            solar = await api.async_get_solar_asset("sol_01J9X")

        assert badges[0].type == HomeBadgeType.BATTERY
        assert badges[0].fill == 0.72
        assert badges[0].status == "Charging"
        assert badges[1].type == HomeBadgeType.UNKNOWN
        assert flows[0].power_flow.source_value(PowerFlowNodeType.SOLAR) == 4.2
        assert flows[0].power_flow.destination_value(PowerFlowNodeType.HOME) == 2.5
        assert flows[0].power_flow.destination_value(PowerFlowNodeType.EV) == 1.7
        assert flows[0].status is not None
        assert flows[0].status.type == PowerFlowStatusType.OPTIMISED
        assert flows[0].websocket_supported is True
        assert locs[0].metadata.grid_area_code == GridAreaCode.SE3
        assert solar.installed_peak_power == 10.4
        assert solar.inverters[0].brand == "SolarEdge"

    await run_with_fake_server(_run)


async def test_battery_v7_and_controls() -> None:
    tm = InMemoryTokenManager(make_jwt(), "ref_1")

    async def _run(fake: FakeSveaServer) -> None:
        fake.add(
            "GET",
            "v7/battery/bat_01J9X",
            payload={
                "id": "bat_01J9X",
                "name": "Homevolt",
                "locationName": "Home",
                "locationId": "loc_01J9X",
                "status": {
                    "badge": {"icon": "Optimizing", "text": "Optimizing"},
                    "description": {"icon": "Charging", "text": "Charging"},
                },
                "modes": {
                    "optOut": False,
                    "options": [
                        {"id": "SmartMode", "active": True, "title": "Smart"},
                        {"id": "SelfConsumption", "active": False, "title": "Self"},
                    ],
                },
                "todaysActivity": {
                    "charging": {"text": "Charged", "value": 8.4, "unit": "kWh"},
                    "discharging": {"text": "Discharged", "value": 5.1, "unit": "kWh"},
                },
                "charge": 72.0,
                "reserve": 20.0,
                "hasPeakShaving": True,
                "isEnergyOptimizationMode": True,
                "isGridServiceMode": True,
                "hasFault": False,
            },
        )
        fake.add(
            "GET",
            "v7/battery/bat_01J9X/forecast",
            payload={
                "timeZone": "Europe/Stockholm",
                "items": [
                    {
                        "active": True,
                        "icon": "Charging",
                        "startTime": "2026-12-27T01:00:00Z",
                        "endTime": "2026-12-27T04:00:00Z",
                        "label": {"main": "Charging", "sub": "Low spot"},
                    }
                ],
                "possibleActions": [],
            },
        )
        fake.add("PUT", "v7/battery/bat_01J9X/configuration", status=200, body="")

        async with aiohttp.ClientSession() as session:
            api = SveaSolarAPI(session, tm, ClientConfig(base_url=fake.base_url))
            bat = await api.async_get_battery("bat_01J9X")
            forecast = await api.async_get_battery_forecast("bat_01J9X")
            await api.async_set_battery_mode("bat_01J9X", BatteryMode.SELF_CONSUMPTION)

        assert bat.charge == 72.0
        assert bat.reserve == 20.0
        assert bat.modes.active_mode == BatteryMode.SMART_MODE
        assert bat.todays_activity.charging is not None
        assert bat.todays_activity.charging.value == 8.4
        assert forecast.items[0].label.main == "Charging"
        mode_req = next(
            r
            for r in fake.requests
            if r.path == "/api/v7/battery/bat_01J9X/configuration"
        )
        assert mode_req.body == {"mode": "SelfConsumption"}

    await run_with_fake_server(_run)


def test_battery_v7_derives_services_and_normalizes_fractions() -> None:
    live = BatteryDetails.from_dict(
        {
            "id": "df5884ba-049b-47e2-b752-9476e6ec9596",
            "name": "Homevolt",
            "locationName": "ÅRNEBO 27",
            "status": {
                "badge": {"icon": "Standby", "text": "Standby"},
                "description": {"icon": "Standby", "text": "Standby"},
            },
            "modes": {
                "optOut": False,
                "options": [
                    {
                        "id": "SelfConsumption",
                        "active": False,
                        "title": "Självförbrukning",
                        "body": "",
                        "services": [],
                    },
                    {
                        "id": "SmartMode",
                        "active": True,
                        "title": "Sunbeam Smart Mode",
                        "body": "",
                        "services": [
                            {
                                "id": "EnergyOptimization",
                                "name": "Energioptimering",
                                "status": "Aktiverat",
                                "alerts": [],
                            },
                            {
                                "id": "GridServices",
                                "name": "Nättjänster (VPP)",
                                "status": "Aktiverat",
                                "alerts": [],
                            },
                        ],
                    },
                ],
            },
            "charge": 0.042,
            "reserve": 0.3,
        }
    )
    assert live.charge == 4.2
    assert live.reserve == 30.0
    assert live.has_active_mode is True
    assert live.has_active_smart_mode is True
    assert live.is_energy_optimization_mode is True
    assert live.is_grid_service_mode is True
    assert live.is_eop_or_vpp is True
    assert live.current_service_mode == (
        BatteryServiceId.ENERGY_OPTIMIZATION,
        BatteryServiceId.GRID_SERVICES,
    )

    self_cons = BatteryDetails.from_dict(
        {
            "id": "bat_2",
            "name": "Homevolt",
            "modes": {
                "options": [
                    {"id": "SelfConsumption", "active": True, "services": []},
                    {"id": "SmartMode", "active": False, "services": []},
                ]
            },
            "charge": 0.0,
            "reserve": 1.0,
        }
    )
    assert self_cons.charge == 0.0
    assert self_cons.reserve == 100.0
    assert self_cons.has_active_mode is True
    assert self_cons.has_active_smart_mode is False
    assert self_cons.is_energy_optimization_mode is False
    assert self_cons.is_grid_service_mode is False
    assert self_cons.is_eop_or_vpp is False

    inactive_svc = BatteryDetails.from_dict(
        {
            "id": "bat_3",
            "name": "Homevolt",
            "modes": {
                "options": [
                    {
                        "id": "SmartMode",
                        "active": True,
                        "services": [
                            {
                                "id": "EnergyOptimization",
                                "name": "Energioptimering",
                                "status": "Inaktiverat",
                            },
                            {
                                "id": "GridServices",
                                "name": "Grid Services",
                                "status": "Inactive",
                            },
                        ],
                    }
                ]
            },
        }
    )
    assert inactive_svc.current_service_mode == ()
    assert inactive_svc.is_energy_optimization_mode is False
    assert inactive_svc.is_grid_service_mode is False
    assert inactive_svc.is_eop_or_vpp is False


async def test_ev_charger_heat_pump_and_economy() -> None:
    tm = InMemoryTokenManager(make_jwt(), "ref_1")
    ev_payload = {
        "id": "veh_01J9X",
        "name": "Polestar 2",
        "vehicleStatus": {
            "maxBatteryLevel": 78.0,
            "batteryLevel": 64.0,
            "range": 295.0,
            "chargeLimit": 80.0,
            "chargingStatus": "SmartCharging",
        },
        "summary": {
            "energyInKwh": 214.6,
            "chargingTimeInHours": 22.5,
            "savings": 146.3,
        },
        "currentSession": {
            "estimates": {"estimatedEnergy": 12.5},
            "schedule": {"estimatedToFinishAt": "2026-12-27T05:30:00Z"},
            "status": "InProgress",
        },
        "vehicleFeatures": {"charging": True, "smartCharging": True},
        "smartChargingStatus": {
            "smartChargingStatus": "Active",
            "dailyDeadline": "07:00",
            "isCharging": True,
            "protectiveChargeLimit": 30.0,
            "warning": None,
        },
        "reliabilityLevel": "Good",
        "hasConnectedCharger": True,
        "intervention": None,
    }
    hp_payload = {
        "id": "hp_01J9X",
        "name": "NIBE S1255",
        "locationId": "loc_01J9X",
        "locationName": "Home",
        "status": "Optimizing",
        "controlOnSpotPrice": True,
        "spotPriceFactorIndex": 5.0,
        "insideTemp": 21.2,
        "targetInsideTemp": 21.5,
        "outsideTemp": 1.8,
        "humidity": 46.0,
        "manufacturer": "NIBE",
        "model": "S1255-12",
        "isOffline": False,
    }

    async def _run(fake: FakeSveaServer) -> None:
        fake.add("GET", "v2/electric-vehicle/veh_01J9X/details", payload=ev_payload)
        fake.add(
            "POST", "v2/electric-vehicle/veh_01J9X/start-charging", payload=ev_payload
        )
        fake.add(
            "POST", "v2/electric-vehicle/veh_01J9X/stop-charging", payload=ev_payload
        )
        fake.add(
            "POST",
            "v2/electric-vehicle/veh_01J9X/smart-charging-policy",
            payload=ev_payload,
        )
        fake.add(
            "GET",
            "v1/ev-charger/evc_01J9X/details",
            payload={
                "id": "evc_01J9X",
                "name": "Home Charger",
                "locationName": "Home",
                "locationId": "loc_01J9X",
                "status": "Charging",
                "intervention": None,
            },
        )
        fake.add("GET", "v1/heat-pump/hp_01J9X", payload=hp_payload)
        fake.add("PUT", "v1/heat-pump/hp_01J9X/target-temperature", payload=hp_payload)
        fake.add("PUT", "v1/heat-pump/hp_01J9X/control-settings", payload=hp_payload)
        fake.add(
            "GET",
            "v1/spot-price/locations",
            payload=[
                {
                    "id": "loc_01J9X",
                    "name": "Home",
                    "timeZone": "Europe/Stockholm",
                    "spotPrices": {
                        "status": "Low",
                        "value": 34.2,
                        "unit": "öre/kWh",
                        "time": "2026-12-26T23:00:00Z",
                        "today": {
                            "lowestAt": "2026-12-26T03:00:00Z",
                            "highestAt": "2026-12-26T17:00:00Z",
                            "average": 54.1,
                            "data": [
                                {
                                    "time": "2026-12-26T23:00:00Z",
                                    "value": 34.2,
                                    "status": "Low",
                                }
                            ],
                        },
                        "tomorrow": None,
                    },
                }
            ],
        )
        fake.add(
            "GET",
            "v1/peak-fee/loc_01J9X",
            payload={
                "contractId": "ctr_01J9X",
                "rootMonth": "2026-12-01T00:00:00Z",
                "peakFee": 428.5,
                "currency": "SEK",
                "averagePeakKwh": 5.3,
                "gridOwnerName": "Ellevio",
            },
        )
        fake.add(
            "GET",
            "v2/economy",
            payload={
                "result": {
                    "savings": {
                        "total": {
                            "title": "Total savings",
                            "type": "SavingsTotal",
                            "locations": [
                                {"id": "loc_01J9X", "year": 6420.5, "week": 142.0}
                            ],
                        }
                    },
                    "earnings": {
                        "total": {
                            "title": "Total earnings",
                            "type": "EarningsTotal",
                            "locations": [
                                {"id": "loc_01J9X", "year": 4980.0, "week": 95.0}
                            ],
                        }
                    },
                    "total": [{"id": "loc_01J9X", "year": 11400.5, "week": 237.0}],
                }
            },
        )
        fake.add(
            "GET",
            "v4/performance-overview",
            payload=[
                {
                    "locationName": "Home",
                    "locationId": "loc_01J9X",
                    "hasEnergyContract": True,
                    "timeZone": "Europe/Stockholm",
                    "performance": {
                        "periodSummary": {
                            "rows": [
                                {
                                    "kind": "Production",
                                    "title": "Solar production",
                                    "total": {"value": 18.6, "unit": "kWh"},
                                }
                            ]
                        }
                    },
                }
            ],
        )
        fake.add(
            "GET",
            "v2/invoices/energy",
            payload=[
                {
                    "url": "https://prod.app.sveasolar.com/invoices/inv_1.pdf",
                    "cost": 1245.0,
                    "status": "Paid",
                }
            ],
        )

        async with aiohttp.ClientSession() as session:
            api = SveaSolarAPI(session, tm, ClientConfig(base_url=fake.base_url))
            ev = await api.async_get_ev_details("veh_01J9X")
            await api.async_start_ev_charging("veh_01J9X")
            await api.async_stop_ev_charging("veh_01J9X")
            await api.async_update_ev_smart_charging_policy(
                "veh_01J9X",
                smart_charging_enabled=True,
                protective_battery_level=30.0,
                daily_deadline="07:00",
                daily_deadline_datetime="2026-12-27T06:00:00Z",
            )
            charger = await api.async_get_ev_charger_details("evc_01J9X")
            hp = await api.async_get_heat_pump("hp_01J9X")
            await api.async_set_heat_pump_target_temperature("hp_01J9X", 22.0)
            await api.async_set_heat_pump_control_settings(
                "hp_01J9X",
                control_on_spot_price=True,
                spot_price_factor_index=6.0,
            )
            prices = await api.async_get_spot_prices()
            peak = await api.async_get_peak_fee("loc_01J9X", date(2026, 12, 1))
            econ = await api.async_get_economy()
            overview = await api.async_get_performance_overview()
            invoices = await api.async_get_energy_invoices()

        assert ev.vehicle_status.charging_status == EvChargingStatus.SMART_CHARGING
        assert ev.smart_charging_status is not None
        assert (
            ev.smart_charging_status.smart_charging_status
            == EvSmartChargingState.ACTIVE
        )
        assert ev.reliability_level == EvReliabilityLevel.GOOD
        assert charger.status == EvChargerStatus.CHARGING
        assert hp.status == HeatPumpStatus.OPTIMIZING
        assert prices[0].spot_prices is not None
        assert prices[0].spot_prices.status == SpotPriceStatus.LOW
        assert peak.peak_fee == 428.5
        peak_req = next(
            r for r in fake.requests if r.path == "/api/v1/peak-fee/loc_01J9X"
        )
        assert peak_req.path_qs == "/api/v1/peak-fee/loc_01J9X?date=2026-12-01"
        savings = econ.location_savings("loc_01J9X")
        assert savings is not None and savings.year == 6420.5
        assert overview[0].solar_production_today == 18.6
        assert invoices[0].cost == 1245.0

    await run_with_fake_server(_run)
