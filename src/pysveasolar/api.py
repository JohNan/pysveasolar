"""Async REST and WebSocket API client for Svea Solar."""

from __future__ import annotations

import logging
from collections.abc import Callable, Mapping
from datetime import date, datetime
from typing import Any

from aiohttp import ClientError, ClientSession, ClientWebSocketResponse, WSMsgType

from pysveasolar.auth import Auth, ClientConfig
from pysveasolar.errors import (
    AuthenticationError,
    CannotConnectError,
    ConnectionClosedError,
    ConnectionFailedError,
    InvalidMessageError,
    WebsocketError,
    WebsocketTimeoutError,
)
from pysveasolar.models import (
    ActivityFeed,
    AppAlert,
    AuthTokens,
    BatteryDetails,
    BatteryForecast,
    BatteryMeasurements,
    BatteryMode,
    EconomySummary,
    EnergyInvoice,
    EvChargerDetails,
    GridAreaCode,
    HeatPumpDetails,
    HomeBadge,
    Households,
    LocationInfo,
    LocationPerformanceDetails,
    LocationPerformanceOverview,
    LocationPowerFlow,
    LocationSpotPrice,
    MonthlyInsights,
    MySystem,
    PeakFee,
    PerformanceBreakdown,
    PerformanceResolution,
    PerformanceTimeSeries,
    SmartChargingLocation,
    SolarAssetDetails,
    User,
    VehicleDetails,
    WebSocketEventType,
    WebSocketMessage,
)
from pysveasolar.token_manager import TokenManager

_LOGGER = logging.getLogger(__name__)


def _format_iso_utc(value: datetime | str) -> str:
    if isinstance(value, str):
        return value
    return value.strftime("%Y-%m-%dT%H:%M:%SZ")


def _format_month_date(value: date | datetime | str) -> str:
    if isinstance(value, str):
        return value
    return value.strftime("%Y-%m-%d")


class SveaSolarAPI:
    """Async client for Svea Solar REST and WebSocket APIs."""

    def __init__(
        self,
        session: ClientSession,
        token_manager: TokenManager,
        config: ClientConfig | None = None,
    ) -> None:
        """Initialize the Svea Solar API client."""
        self.session = session
        self.token_manager = token_manager
        self.config = config or ClientConfig()
        self.auth = Auth(session, token_manager, config=self.config)
        self._active_websockets: set[ClientWebSocketResponse] = set()

    # ------------------------------------------------------------------
    # Authentication
    # ------------------------------------------------------------------

    async def async_login(self, email: str, password: str) -> AuthTokens:
        """Sign in with email and password via POST /api/v2/auth/login."""
        payload = await self.auth.async_request(
            "POST",
            "v2/auth/login",
            json={"email": email, "password": password},
            include_auth=False,
            include_id_token=False,
        )
        tokens = AuthTokens.from_dict(payload or {})
        if not tokens.access_token or not tokens.refresh_token:
            raise AuthenticationError(
                status=401,
                title="Login response missing tokens",
                error_code="user_not_authorized",
            )
        self.token_manager.update(
            tokens.access_token, tokens.refresh_token, tokens.id_token
        )
        _LOGGER.info("Successfully logged in to Svea Solar")
        return tokens

    async def async_refresh_token(self) -> AuthTokens:
        """Force a refresh using POST /api/v2/auth/refresh."""
        await self.auth.async_refresh_access_token()
        return AuthTokens(
            access_token=self.token_manager.access_token or "",
            refresh_token=self.token_manager.refresh_token or "",
            id_token=self.token_manager.id_token,
        )

    # ------------------------------------------------------------------
    # User & Locations
    # ------------------------------------------------------------------

    async def async_get_user(self) -> User:
        """Fetch the authenticated user profile."""
        payload = await self.auth.async_request("GET", "v1/user")
        return User.from_dict(payload or {})

    async def async_get_locations(self) -> list[LocationInfo]:
        """List all locations including grid area metadata."""
        payload = await self.auth.async_request("GET", "v1/location/all")
        return [LocationInfo.from_dict(item) for item in (payload or [])]

    async def async_update_location_grid_area(
        self, location_id: str, grid_area_code: GridAreaCode | str
    ) -> list[LocationInfo]:
        """Update the grid area code for a location."""
        code = (
            grid_area_code.value
            if isinstance(grid_area_code, GridAreaCode)
            else grid_area_code
        )
        payload = await self.auth.async_request(
            "POST",
            f"v1/location/{location_id}/grid-area-code",
            json={"gridAreaCode": code},
        )
        return [LocationInfo.from_dict(item) for item in (payload or [])]

    # ------------------------------------------------------------------
    # Home & Live Data
    # ------------------------------------------------------------------

    async def async_get_home_badges(self) -> list[HomeBadge]:
        """Fetch home badges from GET /api/v2/home."""
        payload = await self.auth.async_request("GET", "v2/home")
        return [HomeBadge.from_dict(item) for item in (payload or [])]

    async def async_get_live_power_flow(self) -> list[LocationPowerFlow]:
        """Fetch live power flow for all locations."""
        payload = await self.auth.async_request("GET", "v1/live-data/power-flow")
        return [LocationPowerFlow.from_dict(item) for item in (payload or [])]

    # ------------------------------------------------------------------
    # System & Assets
    # ------------------------------------------------------------------

    async def async_get_my_system(self) -> MySystem:
        """Fetch system asset inventory from GET /api/v2/my-system."""
        payload = await self.auth.async_request("GET", "v2/my-system")
        return MySystem.from_dict(payload or {})

    async def async_get_solar_asset(self, asset_id: str) -> SolarAssetDetails:
        """Fetch detailed solar installation metadata."""
        payload = await self.auth.async_request("GET", f"v1/assets/solar/{asset_id}")
        return SolarAssetDetails.from_dict(payload or {})

    async def async_rename_asset(self, asset_id: str, name: str) -> None:
        """Rename an asset via PUT /api/v1/assets/{assetId}/name."""
        await self.auth.async_request(
            "PUT",
            f"v1/assets/{asset_id}/name",
            json={"assetName": name},
        )

    # ------------------------------------------------------------------
    # Battery (v7)
    # ------------------------------------------------------------------

    async def async_get_battery(self, battery_id: str) -> BatteryDetails:
        """Fetch battery details from GET /api/v7/battery/{batteryId}."""
        payload = await self.auth.async_request("GET", f"v7/battery/{battery_id}")
        return BatteryDetails.from_dict(payload or {})

    async def async_get_battery_forecast(self, battery_id: str) -> BatteryForecast:
        """Fetch battery forecast from GET /api/v7/battery/{batteryId}/forecast."""
        payload = await self.auth.async_request(
            "GET", f"v7/battery/{battery_id}/forecast"
        )
        return BatteryForecast.from_dict(payload or {})

    async def async_get_battery_measurements(
        self,
        battery_id: str,
        from_date: datetime | str,
        to_date: datetime | str,
        resolution: str = "HOUR",
    ) -> BatteryMeasurements:
        """Fetch battery measurements from GET /api/v7/battery/{batteryId}/measurements."""
        payload = await self.auth.async_request(
            "GET",
            f"v7/battery/{battery_id}/measurements",
            params={
                "from": _format_iso_utc(from_date),
                "to": _format_iso_utc(to_date),
                "resolution": resolution,
            },
        )
        return BatteryMeasurements.from_dict(payload or {})

    async def async_set_battery_mode(
        self, battery_id: str, mode: BatteryMode | str
    ) -> None:
        """Update battery mode via PUT /api/v7/battery/{batteryId}/configuration."""
        mode_value = mode.value if isinstance(mode, BatteryMode) else mode
        await self.auth.async_request(
            "PUT",
            f"v7/battery/{battery_id}/configuration",
            json={"mode": mode_value},
        )

    # ------------------------------------------------------------------
    # Economy, Spot Prices, Peak Fees & Invoices
    # ------------------------------------------------------------------

    async def async_get_economy(self) -> EconomySummary:
        """Fetch economy summary from GET /api/v2/economy."""
        payload = await self.auth.async_request("GET", "v2/economy")
        return EconomySummary.from_dict(payload or {})

    async def async_get_spot_prices(self) -> list[LocationSpotPrice]:
        """Fetch spot prices by location from GET /api/v1/spot-price/locations."""
        payload = await self.auth.async_request("GET", "v1/spot-price/locations")
        return [LocationSpotPrice.from_dict(item) for item in (payload or [])]

    async def async_get_peak_fee(
        self, location_id: str, month_date: date | datetime | str
    ) -> PeakFee:
        """Fetch monthly peak fee from GET /api/v1/peak-fee/{locationId}."""
        payload = await self.auth.async_request(
            "GET",
            f"v1/peak-fee/{location_id}",
            params={"date": _format_month_date(month_date)},
        )
        return PeakFee.from_dict(payload or {})

    async def async_get_energy_invoices(self) -> list[EnergyInvoice]:
        """Fetch energy invoices from GET /api/v2/invoices/energy."""
        payload = await self.auth.async_request("GET", "v2/invoices/energy")
        return [EnergyInvoice.from_dict(item) for item in (payload or [])]

    # ------------------------------------------------------------------
    # Performance & Insights
    # ------------------------------------------------------------------

    async def async_get_performance_overview(
        self,
    ) -> list[LocationPerformanceOverview]:
        """Fetch performance overview from GET /api/v4/performance-overview."""
        payload = await self.auth.async_request("GET", "v4/performance-overview")
        return [LocationPerformanceOverview.from_dict(item) for item in (payload or [])]

    async def async_get_performance_details(
        self,
        from_date: datetime | str,
        to_date: datetime | str,
        resolution: PerformanceResolution | str = PerformanceResolution.HOUR,
        location_id: str | None = None,
    ) -> list[LocationPerformanceDetails]:
        """Fetch performance details from GET /api/v5/dashboard/performance/details."""
        res_value = (
            resolution.value
            if isinstance(resolution, PerformanceResolution)
            else resolution
        )
        params = {
            "fromDate": _format_iso_utc(from_date),
            "toDate": _format_iso_utc(to_date),
            "resolution": res_value,
        }
        if location_id is not None:
            payload = await self.auth.async_request(
                "GET",
                f"v5/dashboard/performance/details/location/{location_id}",
                params=params,
            )
            return [LocationPerformanceDetails.from_dict(payload or {})]
        payload = await self.auth.async_request(
            "GET", "v5/dashboard/performance/details", params=params
        )
        return [LocationPerformanceDetails.from_dict(item) for item in (payload or [])]

    async def async_get_performance_breakdown(
        self,
        location_id: str,
        from_date: datetime | str,
        to_date: datetime | str,
        resolution: PerformanceResolution | str = PerformanceResolution.DAY,
    ) -> PerformanceBreakdown:
        """Fetch v7 performance breakdown for a location."""
        res_value = (
            resolution.value
            if isinstance(resolution, PerformanceResolution)
            else resolution
        )
        payload = await self.auth.async_request(
            "GET",
            f"v7/dashboard/performance/breakdown/location/{location_id}",
            params={
                "from": _format_iso_utc(from_date),
                "to": _format_iso_utc(to_date),
                "resolution": res_value,
            },
        )
        return PerformanceBreakdown.from_dict(payload or {})

    async def async_get_performance_time_series(
        self,
        location_id: str,
        from_date: datetime | str,
        to_date: datetime | str,
    ) -> PerformanceTimeSeries:
        """Fetch v7 performance time series for a location."""
        payload = await self.auth.async_request(
            "GET",
            f"v7/dashboard/performance/time-series/location/{location_id}",
            params={
                "from": _format_iso_utc(from_date),
                "to": _format_iso_utc(to_date),
            },
        )
        return PerformanceTimeSeries.from_dict(payload or {})

    async def async_get_monthly_insights(self, location_id: str) -> MonthlyInsights:
        """Fetch monthly energy insights for a location."""
        payload = await self.auth.async_request(
            "GET", f"v1/insights/location/{location_id}"
        )
        return MonthlyInsights.from_dict(payload or {})

    # ------------------------------------------------------------------
    # Electric Vehicles (v2)
    # ------------------------------------------------------------------

    async def async_get_ev_details(self, vehicle_id: str) -> VehicleDetails:
        """Fetch EV details from GET /api/v2/electric-vehicle/{vehicleId}/details."""
        payload = await self.auth.async_request(
            "GET", f"v2/electric-vehicle/{vehicle_id}/details"
        )
        return VehicleDetails.from_dict(payload or {})

    async def async_start_ev_charging(self, vehicle_id: str) -> VehicleDetails:
        """Start charging an electric vehicle."""
        payload = await self.auth.async_request(
            "POST",
            f"v2/electric-vehicle/{vehicle_id}/start-charging",
            json={},
        )
        return VehicleDetails.from_dict(payload or {})

    async def async_stop_ev_charging(self, vehicle_id: str) -> VehicleDetails:
        """Stop charging an electric vehicle."""
        payload = await self.auth.async_request(
            "POST",
            f"v2/electric-vehicle/{vehicle_id}/stop-charging",
            json={},
        )
        return VehicleDetails.from_dict(payload or {})

    async def async_update_ev_smart_charging_policy(
        self,
        vehicle_id: str,
        *,
        smart_charging_enabled: bool,
        protective_battery_level: float,
        daily_deadline: str,
        daily_deadline_datetime: str | None = None,
    ) -> VehicleDetails:
        """Update EV smart charging policy."""
        body: dict[str, Any] = {
            "protectiveBatteryLevel": protective_battery_level,
            "smartChargingEnabled": smart_charging_enabled,
            "dailyDeadline": daily_deadline,
        }
        if daily_deadline_datetime is not None:
            body["dailyDeadlineDateTime"] = daily_deadline_datetime
        payload = await self.auth.async_request(
            "POST",
            f"v2/electric-vehicle/{vehicle_id}/smart-charging-policy",
            json=body,
        )
        return VehicleDetails.from_dict(payload or {})

    async def async_get_smart_charging_locations(self) -> list[SmartChargingLocation]:
        """List smart charging locations."""
        payload = await self.auth.async_request(
            "GET", "v2/electric-vehicle/smart-charging-locations"
        )
        return [SmartChargingLocation.from_dict(item) for item in (payload or [])]

    # ------------------------------------------------------------------
    # EV Chargers (v1)
    # ------------------------------------------------------------------

    async def async_get_ev_charger_details(self, charger_id: str) -> EvChargerDetails:
        """Fetch EV charger details from GET /api/v1/ev-charger/{chargerId}/details."""
        payload = await self.auth.async_request(
            "GET", f"v1/ev-charger/{charger_id}/details"
        )
        return EvChargerDetails.from_dict(payload or {})

    # ------------------------------------------------------------------
    # Heat Pumps (v1)
    # ------------------------------------------------------------------

    async def async_get_heat_pump(self, heat_pump_id: str) -> HeatPumpDetails:
        """Fetch heat pump details from GET /api/v1/heat-pump/{heatPumpId}."""
        payload = await self.auth.async_request("GET", f"v1/heat-pump/{heat_pump_id}")
        return HeatPumpDetails.from_dict(payload or {})

    async def async_set_heat_pump_target_temperature(
        self, heat_pump_id: str, target_temperature: float
    ) -> HeatPumpDetails:
        """Set target indoor temperature for a heat pump."""
        payload = await self.auth.async_request(
            "PUT",
            f"v1/heat-pump/{heat_pump_id}/target-temperature",
            json={"targetTemperature": target_temperature},
        )
        return HeatPumpDetails.from_dict(payload or {})

    async def async_set_heat_pump_control_settings(
        self,
        heat_pump_id: str,
        *,
        control_on_spot_price: bool,
        spot_price_factor_index: float,
    ) -> HeatPumpDetails:
        """Update spot-price optimization settings for a heat pump."""
        payload = await self.auth.async_request(
            "PUT",
            f"v1/heat-pump/{heat_pump_id}/control-settings",
            json={
                "controlOnSpotPrice": control_on_spot_price,
                "spotPriceFactorIndex": spot_price_factor_index,
            },
        )
        return HeatPumpDetails.from_dict(payload or {})

    # ------------------------------------------------------------------
    # Activity Feed, Alerts & Households
    # ------------------------------------------------------------------

    async def async_get_activity_feed(self) -> ActivityFeed:
        """Fetch detailed activity feed from GET /api/v2/activity-feed/detailed."""
        payload = await self.auth.async_request("GET", "v2/activity-feed/detailed")
        return ActivityFeed.from_dict(payload or {})

    async def async_get_alerts(self) -> list[AppAlert]:
        """Fetch active app alerts from GET /api/v2/alerts."""
        payload = await self.auth.async_request("GET", "v2/alerts")
        return [AppAlert.from_dict(item) for item in (payload or [])]

    async def async_get_households(self) -> Households:
        """Fetch household sharing information."""
        payload = await self.auth.async_request(
            "GET", "v1/household-sharing/households"
        )
        return Households.from_dict(payload or {})

    # ------------------------------------------------------------------
    # WebSockets
    # ------------------------------------------------------------------

    async def async_disconnect_websockets(self) -> None:
        """Close all currently active WebSocket connections."""
        sockets = list(self._active_websockets)
        self._active_websockets.clear()
        for ws in sockets:
            if not ws.closed:
                await ws.close()

    async def async_listen_home_badges(
        self,
        data_callback: Callable[[WebSocketMessage[list[HomeBadge]]], None],
        *,
        connected_callback: Callable[[], None] | None = None,
        keep_alive_callback: Callable[[WebSocketMessage[dict[str, Any]]], None]
        | None = None,
        receive_timeout: float = 60.0,
    ) -> None:
        """Listen to v2/home/ws and dispatch BadgesUpdated events."""

        def _parse(raw: Any) -> list[HomeBadge]:
            if isinstance(raw, list):
                return [
                    HomeBadge.from_dict(item) for item in raw if isinstance(item, dict)
                ]
            return []

        await self._async_ws_listen(
            "v2/home/ws",
            expected_event=WebSocketEventType.BADGES_UPDATED,
            parser=_parse,
            data_callback=data_callback,
            connected_callback=connected_callback,
            keep_alive_callback=keep_alive_callback,
            receive_timeout=receive_timeout,
        )

    async def async_listen_live_power_flow(
        self,
        data_callback: Callable[[WebSocketMessage[LocationPowerFlow]], None],
        *,
        connected_callback: Callable[[], None] | None = None,
        keep_alive_callback: Callable[[WebSocketMessage[dict[str, Any]]], None]
        | None = None,
        receive_timeout: float = 60.0,
    ) -> None:
        """Listen to v1/live-data/power-flow/ws and dispatch LiveData events."""
        await self._async_ws_listen(
            "v1/live-data/power-flow/ws",
            expected_event=WebSocketEventType.LIVE_DATA,
            parser=lambda raw: LocationPowerFlow.from_dict(
                raw if isinstance(raw, Mapping) else {}
            ),
            data_callback=data_callback,
            connected_callback=connected_callback,
            keep_alive_callback=keep_alive_callback,
            receive_timeout=receive_timeout,
        )

    async def async_listen_ev_details(
        self,
        vehicle_id: str,
        data_callback: Callable[[WebSocketMessage[VehicleDetails]], None],
        *,
        connected_callback: Callable[[], None] | None = None,
        keep_alive_callback: Callable[[WebSocketMessage[dict[str, Any]]], None]
        | None = None,
        receive_timeout: float = 60.0,
    ) -> None:
        """Listen to v2/electric-vehicle/{vehicleId}/ws for VehicleDetailsUpdated."""
        await self._async_ws_listen(
            f"v2/electric-vehicle/{vehicle_id}/ws",
            expected_event=WebSocketEventType.VEHICLE_DETAILS_UPDATED,
            parser=lambda raw: VehicleDetails.from_dict(
                raw if isinstance(raw, Mapping) else {}
            ),
            data_callback=data_callback,
            connected_callback=connected_callback,
            keep_alive_callback=keep_alive_callback,
            receive_timeout=receive_timeout,
        )

    async def async_listen_shared_assets(
        self,
        data_callback: Callable[[WebSocketMessage[Households]], None],
        *,
        connected_callback: Callable[[], None] | None = None,
        keep_alive_callback: Callable[[WebSocketMessage[dict[str, Any]]], None]
        | None = None,
        receive_timeout: float = 60.0,
    ) -> None:
        """Listen to v1/ws/shared-assets for SharedAssetsUpdated events."""
        await self._async_ws_listen(
            "v1/ws/shared-assets",
            expected_event=WebSocketEventType.SHARED_ASSETS_UPDATED,
            parser=lambda raw: Households.from_dict(
                raw if isinstance(raw, Mapping) else {}
            ),
            data_callback=data_callback,
            connected_callback=connected_callback,
            keep_alive_callback=keep_alive_callback,
            receive_timeout=receive_timeout,
        )

    async def _async_ws_listen(
        self,
        path: str,
        *,
        expected_event: WebSocketEventType,
        parser: Callable[[Any], Any],
        data_callback: Callable[[WebSocketMessage[Any]], None],
        connected_callback: Callable[[], None] | None,
        keep_alive_callback: Callable[[WebSocketMessage[dict[str, Any]]], None] | None,
        receive_timeout: float,
    ) -> None:
        try:
            ws = await self.auth.async_connect_websocket(
                path, receive_timeout=receive_timeout
            )
        except AuthenticationError:
            raise
        except ClientError as err:
            raise CannotConnectError(f"Failed to connect to {path}: {err}") from err

        self._active_websockets.add(ws)
        try:
            if connected_callback is not None:
                connected_callback()

            while not ws.closed:
                try:
                    message = await ws.receive()
                except TimeoutError as err:
                    raise WebsocketTimeoutError(
                        f"WebSocket {path} timed out after {receive_timeout}s"
                    ) from err

                if message.type in (
                    WSMsgType.CLOSE,
                    WSMsgType.CLOSED,
                    WSMsgType.CLOSING,
                ):
                    raise ConnectionClosedError(f"WebSocket {path} closed")
                if message.type == WSMsgType.ERROR:
                    raise ConnectionFailedError(
                        f"WebSocket {path} error: {ws.exception()}"
                    )
                if message.type != WSMsgType.TEXT:
                    raise InvalidMessageError(
                        f"Unexpected non-text message on {path}: {message.type}"
                    )

                try:
                    envelope = message.json()
                except ValueError as err:
                    _LOGGER.warning("Failed to decode JSON on %s: %s", path, err)
                    continue

                if not isinstance(envelope, Mapping):
                    _LOGGER.warning("Ignoring non-object WS payload on %s", path)
                    continue

                raw_type = envelope.get("type")
                if isinstance(raw_type, str):
                    try:
                        event_type = WebSocketEventType(raw_type)
                    except ValueError:
                        event_type = WebSocketEventType.UNKNOWN
                else:
                    event_type = WebSocketEventType.UNKNOWN

                if event_type == WebSocketEventType.KEEP_ALIVE:
                    if keep_alive_callback is not None:
                        keep_alive_data = envelope.get("data")
                        keep_alive_callback(
                            WebSocketMessage(
                                id=str(envelope.get("id", "")),
                                type=event_type,
                                data=(
                                    dict(keep_alive_data)
                                    if isinstance(keep_alive_data, Mapping)
                                    else {}
                                ),
                                time=str(envelope.get("time", "")),
                                data_content_type=str(
                                    envelope.get("dataContentType", "")
                                ),
                                source=str(envelope.get("source", "")),
                                trace_parent=envelope.get("traceParent"),
                            )
                        )
                    continue

                if event_type != expected_event:
                    _LOGGER.debug(
                        "Ignoring WS event %s on %s (expected %s)",
                        raw_type,
                        path,
                        expected_event.value,
                    )
                    continue

                parsed_data = parser(envelope.get("data"))
                data_callback(
                    WebSocketMessage(
                        id=str(envelope.get("id", "")),
                        type=event_type,
                        data=parsed_data,
                        time=str(envelope.get("time", "")),
                        data_content_type=str(envelope.get("dataContentType", "")),
                        source=str(envelope.get("source", "")),
                        trace_parent=envelope.get("traceParent"),
                    )
                )
        except (AuthenticationError, WebsocketError):
            raise
        except ClientError as err:
            raise ConnectionFailedError(f"WebSocket {path} failed: {err}") from err
        finally:
            self._active_websockets.discard(ws)
            if not ws.closed:
                await ws.close()
