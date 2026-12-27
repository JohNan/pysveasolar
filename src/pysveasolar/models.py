"""Typed dataclass models and StrEnums for the Svea Solar API."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Any, Self


def _as_dict(value: Any) -> Mapping[str, Any]:
    return value if isinstance(value, Mapping) else {}


def _as_list(value: Any) -> list[Any]:
    return value if isinstance(value, list) else []


def _as_str(value: Any, default: str = "") -> str:
    return value if isinstance(value, str) else default


def _as_opt_str(value: Any) -> str | None:
    return value if isinstance(value, str) else None


def _as_float(value: Any, default: float = 0.0) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return default


def _as_opt_float(value: Any) -> float | None:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return float(value)
    return None


def _as_int(value: Any, default: int = 0) -> int:
    if isinstance(value, bool):
        return default
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return default


def _as_opt_int(value: Any) -> int | None:
    if isinstance(value, bool):
        return None
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    return None


def _as_bool(value: Any, default: bool = False) -> bool:
    return value if isinstance(value, bool) else default


def _parse_enum[EnumT: StrEnum](
    enum_cls: type[EnumT], value: Any, default: EnumT
) -> EnumT:
    if isinstance(value, str):
        try:
            return enum_cls(value)
        except ValueError:
            lowered = value.lower()
            for member in enum_cls:
                if member.value.lower() == lowered:
                    return member
    return default


# ---------------------------------------------------------------------------
# Auth & User
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class AuthTokens:
    """Tokens returned by login and refresh endpoints."""

    access_token: str
    refresh_token: str
    id_token: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        """Parse an AuthTokens payload."""
        return cls(
            access_token=_as_str(data.get("accessToken")),
            refresh_token=_as_str(data.get("refreshToken")),
            id_token=_as_opt_str(data.get("idToken")),
        )


@dataclass(frozen=True, slots=True)
class UserContracts:
    """Active contract flags on the user profile."""

    energy: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(energy=_as_bool(data.get("energy")))


@dataclass(frozen=True, slots=True)
class User:
    """User account profile from GET /api/v1/user."""

    id: str
    email: str = ""
    first_name: str = ""
    last_name: str = ""
    city: str | None = None
    country: str | None = None
    country_code: str | None = None
    phone_code: str | None = None
    customer_since: str | None = None
    language: str | None = None
    personal_number: str | None = None
    phone_number: str | None = None
    postal_code: str | None = None
    street_address: str | None = None
    contracts: UserContracts = field(default_factory=UserContracts)
    ambassador_url: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            email=_as_str(data.get("email")),
            first_name=_as_str(data.get("firstName")),
            last_name=_as_str(data.get("lastName")),
            city=_as_opt_str(data.get("city")),
            country=_as_opt_str(data.get("country")),
            country_code=_as_opt_str(data.get("countryCode")),
            phone_code=_as_opt_str(data.get("phoneCode")),
            customer_since=_as_opt_str(data.get("customerSince")),
            language=_as_opt_str(data.get("language")),
            personal_number=_as_opt_str(data.get("personalNumber")),
            phone_number=_as_opt_str(data.get("phoneNumber")),
            postal_code=_as_opt_str(data.get("postalCode")),
            street_address=_as_opt_str(data.get("streetAddress")),
            contracts=UserContracts.from_dict(_as_dict(data.get("contracts"))),
            ambassador_url=_as_opt_str(data.get("ambassadorUrl")),
        )


# ---------------------------------------------------------------------------
# Home Badges
# ---------------------------------------------------------------------------


class HomeBadgeType(StrEnum):
    BATTERY = "Battery"
    ENERGY_CONTRACT = "EnergyContract"
    ELECTRIC_VEHICLE = "ElectricVehicle"
    ELECTRIC_VEHICLE_CHARGER = "ElectricVehicleCharger"
    ENERGY_ONBOARDING = "EnergyOnboarding"
    SOLAR_INSTALLATION_JOURNEY = "SolarInstallationJourney"
    HEAT_PUMP = "HeatPump"
    EV_CONNECTING = "EvConnecting"
    LOADING = "Loading"
    UNKNOWN = "Unknown"
    ADD_NEW = "AddNew"
    GHOST = "Ghost"


@dataclass(frozen=True, slots=True)
class HomeBadge:
    """Home badge from GET /api/v2/home and v2/home/ws."""

    id: str
    title: str
    subtitle: str | None
    target: str | None
    image: str | None
    type: HomeBadgeType
    action_required: bool
    fill: float | None
    props: Mapping[str, Any] = field(default_factory=dict)

    @property
    def status(self) -> str | None:
        """Return `props['status']` when present."""
        return _as_opt_str(self.props.get("status"))

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        props_raw = data.get("props")
        props = dict(props_raw) if isinstance(props_raw, Mapping) else {}
        return cls(
            id=_as_str(data.get("id")),
            title=_as_str(data.get("title")),
            subtitle=_as_opt_str(data.get("subtitle")),
            target=_as_opt_str(data.get("target")),
            image=_as_opt_str(data.get("image")),
            type=_parse_enum(HomeBadgeType, data.get("type"), HomeBadgeType.UNKNOWN),
            action_required=_as_bool(data.get("actionRequired")),
            fill=_as_opt_float(data.get("fill")),
            props=props,
        )


# ---------------------------------------------------------------------------
# Live Power Flow
# ---------------------------------------------------------------------------


class PowerFlowNodeType(StrEnum):
    SOLAR = "Solar"
    BATTERY = "Battery"
    GRID = "Grid"
    HOME = "Home"
    EV = "EV"
    NONE = "None"


class PowerFlowStatusType(StrEnum):
    OPTIMISED = "Optimised"
    GREEN_GRID = "GreenGrid"
    SELF_SUFFICIENT = "SelfSufficient"
    GRID_ASSISTED = "GridAssisted"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class Weather:
    """Weather summary attached to a live power flow location."""

    description: str
    main: str
    icon: str
    temperature: float | None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            description=_as_str(data.get("description")),
            main=_as_str(data.get("main")),
            icon=_as_str(data.get("icon")),
            temperature=_as_opt_float(data.get("temperature")),
        )


@dataclass(frozen=True, slots=True)
class PowerFlowNode:
    """Single source or destination entry in power flow."""

    type: PowerFlowNodeType
    value: float
    size: float
    unit: str
    title: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            type=_parse_enum(
                PowerFlowNodeType, data.get("type"), PowerFlowNodeType.NONE
            ),
            value=_as_float(data.get("value")),
            size=_as_float(data.get("size")),
            unit=_as_str(data.get("unit"), "kW"),
            title=_as_str(data.get("title")),
        )


@dataclass(frozen=True, slots=True)
class PowerFlow:
    """Live power flow graph for a location."""

    sources: tuple[PowerFlowNode, ...] = ()
    destinations: tuple[PowerFlowNode, ...] = ()
    filtered_sources: tuple[PowerFlowNode, ...] = ()
    filtered_destinations: tuple[PowerFlowNode, ...] = ()

    def source_value(self, node_type: PowerFlowNodeType) -> float:
        """Return power value for a source node type (0.0 if absent)."""
        for node in self.sources:
            if node.type == node_type:
                return node.value
        return 0.0

    def destination_value(self, node_type: PowerFlowNodeType) -> float:
        """Return power value for a destination node type (0.0 if absent)."""
        for node in self.destinations:
            if node.type == node_type:
                return node.value
        return 0.0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            sources=tuple(
                PowerFlowNode.from_dict(_as_dict(item))
                for item in _as_list(data.get("sources"))
            ),
            destinations=tuple(
                PowerFlowNode.from_dict(_as_dict(item))
                for item in _as_list(data.get("destinations"))
            ),
            filtered_sources=tuple(
                PowerFlowNode.from_dict(_as_dict(item))
                for item in _as_list(data.get("filteredSources"))
            ),
            filtered_destinations=tuple(
                PowerFlowNode.from_dict(_as_dict(item))
                for item in _as_list(data.get("filteredDestinations"))
            ),
        )


@dataclass(frozen=True, slots=True)
class PowerFlowStatus:
    """Status summary for live power flow."""

    type: PowerFlowStatusType
    name: str | None = None
    description_text: str | None = None
    description_insert: float | None = None
    summary_title: str | None = None
    message_title: str | None = None
    message_body: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        description = _as_dict(data.get("description"))
        summary = _as_dict(data.get("summary"))
        message = _as_dict(data.get("message"))
        return cls(
            type=_parse_enum(
                PowerFlowStatusType, data.get("type"), PowerFlowStatusType.UNKNOWN
            ),
            name=_as_opt_str(data.get("name")),
            description_text=_as_opt_str(description.get("text")),
            description_insert=_as_opt_float(description.get("insert")),
            summary_title=_as_opt_str(summary.get("title")),
            message_title=_as_opt_str(message.get("title")),
            message_body=_as_opt_str(message.get("body")),
        )


@dataclass(frozen=True, slots=True)
class LocationPowerFlow:
    """Location live power flow entry from REST or WebSocket."""

    id: str
    name: str
    city: str | None
    weather: Weather | None
    power_flow: PowerFlow
    status: PowerFlowStatus | None
    websocket_supported: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        weather_raw = data.get("weather")
        status_raw = data.get("status")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            city=_as_opt_str(data.get("city")),
            weather=(
                Weather.from_dict(weather_raw)
                if isinstance(weather_raw, Mapping)
                else None
            ),
            power_flow=PowerFlow.from_dict(_as_dict(data.get("powerFlow"))),
            status=(
                PowerFlowStatus.from_dict(status_raw)
                if isinstance(status_raw, Mapping)
                else None
            ),
            websocket_supported=_as_bool(data.get("websocketSupported")),
        )


# ---------------------------------------------------------------------------
# System & Assets
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class SolarSummary:
    """Solar system entry inside GET /api/v2/my-system."""

    id: str
    location_id: str
    active: bool
    role: str
    system_power: str | None = None
    remote_site_id: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            location_id=_as_str(data.get("locationId")),
            active=_as_bool(data.get("active")),
            role=_as_str(data.get("role")),
            system_power=_as_opt_str(data.get("systemPower")),
            remote_site_id=_as_opt_str(data.get("remoteSiteId")),
        )


@dataclass(frozen=True, slots=True)
class EnergyContractSummary:
    """Energy contract entry inside GET /api/v2/my-system."""

    id: str
    location_id: str
    type: str
    is_active: bool
    role: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            location_id=_as_str(data.get("locationId")),
            type=_as_str(data.get("type")),
            is_active=_as_bool(data.get("isActive")),
            role=_as_str(data.get("role")),
        )


@dataclass(frozen=True, slots=True)
class BatterySummary:
    """Battery summary inside GET /api/v2/my-system."""

    id: str
    location_id: str
    name: str
    role: str
    image_url: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            location_id=_as_str(data.get("locationId")),
            name=_as_str(data.get("name")),
            role=_as_str(data.get("role")),
            image_url=_as_opt_str(data.get("imageUrl")),
        )


@dataclass(frozen=True, slots=True)
class HeatPumpSummary:
    """Heat pump summary inside GET /api/v2/my-system."""

    id: str
    location_id: str
    name: str
    is_connected: bool
    role: str
    image_url: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            location_id=_as_str(data.get("locationId")),
            name=_as_str(data.get("name")),
            is_connected=_as_bool(data.get("isConnected")),
            role=_as_str(data.get("role")),
            image_url=_as_opt_str(data.get("imageUrl")),
        )


@dataclass(frozen=True, slots=True)
class EvChargerSummary:
    """EV charger summary inside GET /api/v2/my-system."""

    id: str
    name: str
    role: str
    is_reachable: bool
    location_id: str | None = None
    image_url: str | None = None
    status: str | None = None
    is_plugged_in: bool | None = None
    is_charging: bool | None = None
    charge_rate: float | None = None
    charge_rate_limit: float | None = None
    plugged_in_vehicle_id: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            role=_as_str(data.get("role")),
            is_reachable=_as_bool(data.get("isReachable")),
            location_id=_as_opt_str(data.get("locationId")),
            image_url=_as_opt_str(data.get("imageUrl")),
            status=_as_opt_str(data.get("status")),
            is_plugged_in=(
                data["isPluggedIn"]
                if isinstance(data.get("isPluggedIn"), bool)
                else None
            ),
            is_charging=(
                data["isCharging"] if isinstance(data.get("isCharging"), bool) else None
            ),
            charge_rate=_as_opt_float(data.get("chargeRate")),
            charge_rate_limit=_as_opt_float(data.get("chargeRateLimit")),
            plugged_in_vehicle_id=_as_opt_str(data.get("pluggedInVehicleId")),
        )


@dataclass(frozen=True, slots=True)
class ElectricVehicleSummary:
    """EV summary inside GET /api/v2/my-system."""

    id: str
    name: str
    is_connected: bool
    role: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            is_connected=_as_bool(data.get("isConnected")),
            role=_as_str(data.get("role")),
        )


@dataclass(frozen=True, slots=True)
class SystemLocation:
    """Location entry inside GET /api/v2/my-system."""

    id: str
    name: str
    solar: tuple[SolarSummary, ...] = ()
    energy_contracts: tuple[EnergyContractSummary, ...] = ()
    battery: BatterySummary | None = None
    heat_pumps: tuple[HeatPumpSummary, ...] = ()
    ev_chargers: tuple[EvChargerSummary, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        battery_raw = data.get("battery")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            solar=tuple(
                SolarSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("solar"))
            ),
            energy_contracts=tuple(
                EnergyContractSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("energyContracts"))
            ),
            battery=(
                BatterySummary.from_dict(battery_raw)
                if isinstance(battery_raw, Mapping)
                else None
            ),
            heat_pumps=tuple(
                HeatPumpSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("heatPumps"))
            ),
            ev_chargers=tuple(
                EvChargerSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("evChargers"))
            ),
        )


@dataclass(frozen=True, slots=True)
class MySystem:
    """Complete response from GET /api/v2/my-system."""

    locations: tuple[SystemLocation, ...] = ()
    electric_vehicles: tuple[ElectricVehicleSummary, ...] = ()
    ev_chargers: tuple[EvChargerSummary, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            locations=tuple(
                SystemLocation.from_dict(_as_dict(item))
                for item in _as_list(data.get("locations"))
            ),
            electric_vehicles=tuple(
                ElectricVehicleSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("electricVehicles"))
            ),
            ev_chargers=tuple(
                EvChargerSummary.from_dict(_as_dict(item))
                for item in _as_list(data.get("evChargers"))
            ),
        )


@dataclass(frozen=True, slots=True)
class SolarInverter:
    brand: str
    description: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            brand=_as_str(data.get("brand")),
            description=_as_str(data.get("description")),
        )


@dataclass(frozen=True, slots=True)
class SolarPanel:
    count: int
    description: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            count=_as_int(data.get("count")),
            description=_as_str(data.get("description")),
        )


@dataclass(frozen=True, slots=True)
class SolarAssetDetails:
    """Detailed solar installation info from GET /api/v1/assets/solar/{assetId}."""

    id: str
    location_id: str
    location_name: str | None
    active: bool
    has_storage: bool
    installed_peak_power: float | None
    inverters: tuple[SolarInverter, ...] = ()
    panels: tuple[SolarPanel, ...] = ()
    status: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        location = _as_dict(data.get("location"))
        return cls(
            id=_as_str(data.get("id")),
            location_id=_as_str(data.get("locationId")),
            location_name=_as_opt_str(location.get("name")),
            active=_as_bool(data.get("active")),
            has_storage=_as_bool(data.get("hasStorage")),
            installed_peak_power=_as_opt_float(data.get("installedPeakPower")),
            inverters=tuple(
                SolarInverter.from_dict(_as_dict(item))
                for item in _as_list(data.get("inverters"))
            ),
            panels=tuple(
                SolarPanel.from_dict(_as_dict(item))
                for item in _as_list(data.get("panels"))
            ),
            status=_as_opt_str(data.get("status")),
        )


class GridAreaCode(StrEnum):
    SE1 = "SE1"
    SE2 = "SE2"
    SE3 = "SE3"
    SE4 = "SE4"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class LocationMetadata:
    grid_area_code: GridAreaCode = GridAreaCode.UNKNOWN
    grid_site_id_consumption: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            grid_area_code=_parse_enum(
                GridAreaCode, data.get("gridAreaCode"), GridAreaCode.UNKNOWN
            ),
            grid_site_id_consumption=_as_opt_str(data.get("gridSiteIdConsumption")),
        )


@dataclass(frozen=True, slots=True)
class LocationInfo:
    """Location metadata from GET /api/v1/location/all."""

    id: str
    display_name: str
    street_address: str | None = None
    city: str | None = None
    country: str | None = None
    postal_code: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    metadata: LocationMetadata = field(default_factory=LocationMetadata)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            display_name=_as_str(data.get("displayName")),
            street_address=_as_opt_str(data.get("streetAddress")),
            city=_as_opt_str(data.get("city")),
            country=_as_opt_str(data.get("country")),
            postal_code=_as_opt_str(data.get("postalCode")),
            latitude=_as_opt_float(data.get("latitude")),
            longitude=_as_opt_float(data.get("longitude")),
            metadata=LocationMetadata.from_dict(_as_dict(data.get("metadata"))),
        )


# ---------------------------------------------------------------------------
# Battery (v7)
# ---------------------------------------------------------------------------


class BatteryMode(StrEnum):
    SELF_CONSUMPTION = "SelfConsumption"
    SMART_MODE = "SmartMode"
    UNKNOWN = "Unknown"


class BatteryServiceId(StrEnum):
    ENERGY_OPTIMIZATION = "EnergyOptimization"
    GRID_SERVICES = "GridServices"
    UNKNOWN = "Unknown"


class BatteryStatusIcon(StrEnum):
    ONBOARDING = "Onboarding"
    OPTIMIZING = "Optimizing"
    BALANCING = "Balancing"
    ALERT = "Alert"
    FULLY_CHARGED = "FullyCharged"
    PEAK_SHAVING = "PeakShaving"
    STANDBY = "Standby"
    CHARGING = "Charging"
    DISCHARGING = "Discharging"
    OFFLINE = "Offline"
    TESTING = "Testing"
    IDLE = "Idle"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class BatteryAlert:
    type: str
    title: str
    description: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            type=_as_str(data.get("type")),
            title=_as_str(data.get("title")),
            description=_as_str(data.get("description")),
        )


@dataclass(frozen=True, slots=True)
class BatteryModeService:
    id: BatteryServiceId
    name: str
    status: str
    alerts: tuple[BatteryAlert, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_parse_enum(BatteryServiceId, data.get("id"), BatteryServiceId.UNKNOWN),
            name=_as_str(data.get("name")),
            status=_as_str(data.get("status")),
            alerts=tuple(
                BatteryAlert.from_dict(_as_dict(item))
                for item in _as_list(data.get("alerts"))
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryModeOption:
    id: BatteryMode
    active: bool
    title: str
    body: str
    services: tuple[BatteryModeService, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_parse_enum(BatteryMode, data.get("id"), BatteryMode.UNKNOWN),
            active=_as_bool(data.get("active")),
            title=_as_str(data.get("title")),
            body=_as_str(data.get("body")),
            services=tuple(
                BatteryModeService.from_dict(_as_dict(item))
                for item in _as_list(data.get("services"))
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryModes:
    opt_out: bool = False
    options: tuple[BatteryModeOption, ...] = ()

    @property
    def active_mode(self) -> BatteryMode:
        for option in self.options:
            if option.active:
                return option.id
        return BatteryMode.UNKNOWN

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            opt_out=_as_bool(data.get("optOut")),
            options=tuple(
                BatteryModeOption.from_dict(_as_dict(item))
                for item in _as_list(data.get("options"))
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryActivityMetric:
    text: str
    value: float
    unit: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            text=_as_str(data.get("text")),
            value=_as_float(data.get("value")),
            unit=_as_str(data.get("unit"), "kWh"),
        )


@dataclass(frozen=True, slots=True)
class BatteryTodaysActivity:
    charging: BatteryActivityMetric | None = None
    discharging: BatteryActivityMetric | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        charging_raw = data.get("charging")
        discharging_raw = data.get("discharging")
        return cls(
            charging=(
                BatteryActivityMetric.from_dict(charging_raw)
                if isinstance(charging_raw, Mapping)
                else None
            ),
            discharging=(
                BatteryActivityMetric.from_dict(discharging_raw)
                if isinstance(discharging_raw, Mapping)
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryStatusBadge:
    icon: BatteryStatusIcon
    text: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            icon=_parse_enum(
                BatteryStatusIcon, data.get("icon"), BatteryStatusIcon.UNKNOWN
            ),
            text=_as_str(data.get("text")),
        )


@dataclass(frozen=True, slots=True)
class BatteryStatus:
    badge: BatteryStatusBadge | None = None
    description: BatteryStatusBadge | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        badge_raw = data.get("badge")
        desc_raw = data.get("description")
        return cls(
            badge=(
                BatteryStatusBadge.from_dict(badge_raw)
                if isinstance(badge_raw, Mapping)
                else None
            ),
            description=(
                BatteryStatusBadge.from_dict(desc_raw)
                if isinstance(desc_raw, Mapping)
                else None
            ),
        )


_INACTIVE_SERVICE_STATUSES = frozenset(
    {
        "inactive",
        "inaktiv",
        "inaktiverat",
        "inaktiverad",
        "disabled",
        "avstängt",
        "avstängd",
        "off",
        "paused",
        "pausat",
        "pausad",
        "pending",
        "väntar",
        "error",
        "fel",
    }
)


def _normalize_percentage(value: float | None) -> float | None:
    """Normalize 0.0-1.0 fraction values to 0-100 percentages."""
    if value is None:
        return None
    if 0.0 <= value <= 1.0:
        return round(value * 100.0, 2)
    return round(value, 2)


def _is_service_active(service: BatteryModeService) -> bool:
    """Return True when a battery service is active (locale-resilient)."""
    return (
        service.id != BatteryServiceId.UNKNOWN
        and service.status.strip().lower() not in _INACTIVE_SERVICE_STATUSES
    )


@dataclass(frozen=True, slots=True)
class BatteryDetails:
    """Battery details from GET /api/v7/battery/{batteryId}."""

    id: str
    name: str
    location_id: str
    location_name: str
    image: str | None = None
    is_testing: bool = False
    status: BatteryStatus = field(default_factory=BatteryStatus)
    modes: BatteryModes = field(default_factory=BatteryModes)
    todays_activity: BatteryTodaysActivity = field(
        default_factory=BatteryTodaysActivity
    )
    alerts: tuple[BatteryAlert, ...] = ()
    charge: float | None = None
    reserve: float | None = None
    has_peak_shaving: bool = False
    current_service_mode: tuple[BatteryServiceId, ...] = ()
    has_active_mode: bool = False
    has_active_smart_mode: bool = False
    is_eop_or_vpp: bool = False
    is_energy_optimization_mode: bool = False
    is_grid_service_mode: bool = False
    battery_percentage: str | None = None
    battery_reserve: str | None = None
    has_fault: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        modes = BatteryModes.from_dict(_as_dict(data.get("modes")))
        active_option = next((opt for opt in modes.options if opt.active), None)
        derived_services = (
            tuple(svc.id for svc in active_option.services if _is_service_active(svc))
            if active_option is not None
            else ()
        )
        raw_service_mode = tuple(
            _parse_enum(BatteryServiceId, item, BatteryServiceId.UNKNOWN)
            for item in _as_list(data.get("currentServiceMode"))
        )
        current_service_mode = raw_service_mode or derived_services

        raw_has_active = data.get("hasActiveMode")
        has_active_mode = (
            raw_has_active
            if isinstance(raw_has_active, bool)
            else active_option is not None
        )
        raw_has_smart = data.get("hasActiveSmartMode")
        has_active_smart_mode = (
            raw_has_smart
            if isinstance(raw_has_smart, bool)
            else (
                active_option is not None and active_option.id == BatteryMode.SMART_MODE
            )
        )
        raw_eop = data.get("isEnergyOptimizationMode")
        is_energy_optimization_mode = (
            raw_eop
            if isinstance(raw_eop, bool)
            else BatteryServiceId.ENERGY_OPTIMIZATION in current_service_mode
        )
        raw_grid = data.get("isGridServiceMode")
        is_grid_service_mode = (
            raw_grid
            if isinstance(raw_grid, bool)
            else BatteryServiceId.GRID_SERVICES in current_service_mode
        )
        raw_eop_or_vpp = data.get("isEOPOrVPP")
        is_eop_or_vpp = (
            raw_eop_or_vpp
            if isinstance(raw_eop_or_vpp, bool)
            else (is_energy_optimization_mode or is_grid_service_mode)
        )

        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            image=_as_opt_str(data.get("image")),
            is_testing=_as_bool(data.get("isTesting")),
            status=BatteryStatus.from_dict(_as_dict(data.get("status"))),
            modes=modes,
            todays_activity=BatteryTodaysActivity.from_dict(
                _as_dict(data.get("todaysActivity"))
            ),
            alerts=tuple(
                BatteryAlert.from_dict(_as_dict(item))
                for item in _as_list(data.get("alerts"))
            ),
            charge=_normalize_percentage(_as_opt_float(data.get("charge"))),
            reserve=_normalize_percentage(_as_opt_float(data.get("reserve"))),
            has_peak_shaving=_as_bool(data.get("hasPeakShaving")),
            current_service_mode=current_service_mode,
            has_active_mode=has_active_mode,
            has_active_smart_mode=has_active_smart_mode,
            is_eop_or_vpp=is_eop_or_vpp,
            is_energy_optimization_mode=is_energy_optimization_mode,
            is_grid_service_mode=is_grid_service_mode,
            battery_percentage=_as_opt_str(data.get("batteryPercentage")),
            battery_reserve=_as_opt_str(data.get("batteryReserve")),
            has_fault=_as_bool(data.get("hasFault")),
        )


@dataclass(frozen=True, slots=True)
class BatteryForecastLabel:
    main: str
    sub: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            main=_as_str(data.get("main")),
            sub=_as_opt_str(data.get("sub")),
        )


@dataclass(frozen=True, slots=True)
class BatteryForecastItem:
    active: bool
    icon: BatteryStatusIcon
    start_time: str
    end_time: str
    label: BatteryForecastLabel

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            active=_as_bool(data.get("active")),
            icon=_parse_enum(
                BatteryStatusIcon, data.get("icon"), BatteryStatusIcon.UNKNOWN
            ),
            start_time=_as_str(data.get("startTime")),
            end_time=_as_str(data.get("endTime")),
            label=BatteryForecastLabel.from_dict(_as_dict(data.get("label"))),
        )


@dataclass(frozen=True, slots=True)
class BatteryForecastAction:
    title: str
    body: str
    icon: BatteryStatusIcon

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            title=_as_str(data.get("title")),
            body=_as_str(data.get("body")),
            icon=_parse_enum(
                BatteryStatusIcon, data.get("icon"), BatteryStatusIcon.UNKNOWN
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryForecast:
    """Battery forecast from GET /api/v7/battery/{batteryId}/forecast."""

    time_zone: str
    items: tuple[BatteryForecastItem, ...] = ()
    possible_actions: tuple[BatteryForecastAction, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            time_zone=_as_str(data.get("timeZone")),
            items=tuple(
                BatteryForecastItem.from_dict(_as_dict(item))
                for item in _as_list(data.get("items"))
            ),
            possible_actions=tuple(
                BatteryForecastAction.from_dict(_as_dict(item))
                for item in _as_list(data.get("possibleActions"))
            ),
        )


@dataclass(frozen=True, slots=True)
class BatteryMeasurements:
    """Battery measurements from GET /api/v7/battery/{batteryId}/measurements."""

    battery_id: str
    battery_name: str
    location_id: str
    location_name: str
    title: str
    time_zone: str
    raw: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            battery_id=_as_str(data.get("batteryId")),
            battery_name=_as_str(data.get("batteryName")),
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            title=_as_str(data.get("title")),
            time_zone=_as_str(data.get("timeZone")),
            raw=dict(data),
        )


# ---------------------------------------------------------------------------
# Spot Prices, Peak Fees, Economy & Invoices
# ---------------------------------------------------------------------------


class SpotPriceStatus(StrEnum):
    UNKNOWN = "Unknown"
    HIGH = "High"
    MODERATE = "Moderate"
    LOW = "Low"


@dataclass(frozen=True, slots=True)
class SpotPricePoint:
    time: str
    value: float
    status: SpotPriceStatus

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            time=_as_str(data.get("time")),
            value=_as_float(data.get("value")),
            status=_parse_enum(
                SpotPriceStatus, data.get("status"), SpotPriceStatus.UNKNOWN
            ),
        )


@dataclass(frozen=True, slots=True)
class SpotPricePeriod:
    lowest_at: str | None
    highest_at: str | None
    average: float | None
    data: tuple[SpotPricePoint, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            lowest_at=_as_opt_str(data.get("lowestAt")),
            highest_at=_as_opt_str(data.get("highestAt")),
            average=_as_opt_float(data.get("average")),
            data=tuple(
                SpotPricePoint.from_dict(_as_dict(item))
                for item in _as_list(data.get("data"))
            ),
        )


@dataclass(frozen=True, slots=True)
class SpotPrices:
    status: SpotPriceStatus
    value: float | None
    unit: str
    time: str | None
    two_days: SpotPricePeriod | None = None
    today: SpotPricePeriod | None = None
    tomorrow: SpotPricePeriod | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        def _opt_period(key: str) -> SpotPricePeriod | None:
            raw = data.get(key)
            return SpotPricePeriod.from_dict(raw) if isinstance(raw, Mapping) else None

        return cls(
            status=_parse_enum(
                SpotPriceStatus, data.get("status"), SpotPriceStatus.UNKNOWN
            ),
            value=_as_opt_float(data.get("value")),
            unit=_as_str(data.get("unit"), "öre/kWh"),
            time=_as_opt_str(data.get("time")),
            two_days=_opt_period("twoDays"),
            today=_opt_period("today"),
            tomorrow=_opt_period("tomorrow"),
        )


@dataclass(frozen=True, slots=True)
class LocationSpotPrice:
    """Location spot prices from GET /api/v1/spot-price/locations."""

    id: str
    name: str
    time_zone: str
    spot_prices: SpotPrices | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        raw = data.get("spotPrices")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            time_zone=_as_str(data.get("timeZone")),
            spot_prices=(
                SpotPrices.from_dict(raw) if isinstance(raw, Mapping) else None
            ),
        )


@dataclass(frozen=True, slots=True)
class PeakEntry:
    start_time_utc: str
    kwh: float
    adjusted_kwh: float
    discount_percent: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            start_time_utc=_as_str(data.get("startTimeUtc")),
            kwh=_as_float(data.get("kwh")),
            adjusted_kwh=_as_float(data.get("adjustedKwh")),
            discount_percent=_as_float(data.get("discountPercent")),
        )


@dataclass(frozen=True, slots=True)
class PreviousPeakFee:
    root_month: str
    peak_fee: float
    currency: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            root_month=_as_str(data.get("rootMonth")),
            peak_fee=_as_float(data.get("peakFee")),
            currency=_as_str(data.get("currency"), "SEK"),
        )


@dataclass(frozen=True, slots=True)
class PeakFee:
    """Monthly peak fee data from GET /api/v1/peak-fee/{locationId}."""

    contract_id: str | None
    root_month: str | None
    peak_fee: float | None
    currency: str
    average_peak_kwh: float | None
    data_up_to_utc: str | None
    peaks: tuple[PeakEntry, ...] = ()
    previous: PreviousPeakFee | None = None
    grid_owner_name: str | None = None
    time_zone: str | None = None
    message: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        prev_raw = data.get("previous")
        return cls(
            contract_id=_as_opt_str(data.get("contractId")),
            root_month=_as_opt_str(data.get("rootMonth")),
            peak_fee=_as_opt_float(data.get("peakFee")),
            currency=_as_str(data.get("currency"), "SEK"),
            average_peak_kwh=_as_opt_float(data.get("averagePeakKwh")),
            data_up_to_utc=_as_opt_str(data.get("dataUpToUtc")),
            peaks=tuple(
                PeakEntry.from_dict(_as_dict(item))
                for item in _as_list(data.get("peaks"))
            ),
            previous=(
                PreviousPeakFee.from_dict(prev_raw)
                if isinstance(prev_raw, Mapping)
                else None
            ),
            grid_owner_name=_as_opt_str(data.get("gridOwnerName")),
            time_zone=_as_opt_str(data.get("timeZone")),
            message=_as_opt_str(data.get("message")),
        )


@dataclass(frozen=True, slots=True)
class EconomyLocationAmount:
    id: str
    year: float
    week: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            year=_as_float(data.get("year")),
            week=_as_float(data.get("week")),
        )


@dataclass(frozen=True, slots=True)
class EconomyItem:
    title: str
    type: str
    locations: tuple[EconomyLocationAmount, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            title=_as_str(data.get("title")),
            type=_as_str(data.get("type"), "Unknown"),
            locations=tuple(
                EconomyLocationAmount.from_dict(_as_dict(item))
                for item in _as_list(data.get("locations"))
            ),
        )


@dataclass(frozen=True, slots=True)
class EconomySection:
    total: EconomyItem | None = None
    items: tuple[EconomyItem, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        total_raw = data.get("total")
        return cls(
            total=(
                EconomyItem.from_dict(total_raw)
                if isinstance(total_raw, Mapping)
                else None
            ),
            items=tuple(
                EconomyItem.from_dict(_as_dict(item))
                for item in _as_list(data.get("items"))
            ),
        )


@dataclass(frozen=True, slots=True)
class EconomyCostLocation:
    id: str
    with_sunbeam: float
    without_sunbeam: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            with_sunbeam=_as_float(data.get("withSunbeam")),
            without_sunbeam=_as_float(data.get("withoutSunbeam")),
        )


@dataclass(frozen=True, slots=True)
class EconomyCostYear:
    year: str
    locations: tuple[EconomyCostLocation, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            year=_as_str(data.get("year")),
            locations=tuple(
                EconomyCostLocation.from_dict(_as_dict(item))
                for item in _as_list(data.get("locations"))
            ),
        )


@dataclass(frozen=True, slots=True)
class EconomyCosts:
    title: str | None = None
    footnote: str | None = None
    years: tuple[EconomyCostYear, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            title=_as_opt_str(data.get("title")),
            footnote=_as_opt_str(data.get("footnote")),
            years=tuple(
                EconomyCostYear.from_dict(_as_dict(item))
                for item in _as_list(data.get("years"))
            ),
        )


@dataclass(frozen=True, slots=True)
class EconomySummary:
    """Economy summary from GET /api/v2/economy."""

    savings: EconomySection = field(default_factory=EconomySection)
    earnings: EconomySection = field(default_factory=EconomySection)
    costs: EconomyCosts = field(default_factory=EconomyCosts)
    total: tuple[EconomyLocationAmount, ...] = ()
    referral_url: str | None = None

    def location_savings(self, location_id: str) -> EconomyLocationAmount | None:
        if self.savings.total is None:
            return None
        return next(
            (loc for loc in self.savings.total.locations if loc.id == location_id),
            None,
        )

    def location_earnings(self, location_id: str) -> EconomyLocationAmount | None:
        if self.earnings.total is None:
            return None
        return next(
            (loc for loc in self.earnings.total.locations if loc.id == location_id),
            None,
        )

    def location_total(self, location_id: str) -> EconomyLocationAmount | None:
        return next((loc for loc in self.total if loc.id == location_id), None)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        result = _as_dict(data.get("result")) if "result" in data else data
        return cls(
            savings=EconomySection.from_dict(_as_dict(result.get("savings"))),
            earnings=EconomySection.from_dict(_as_dict(result.get("earnings"))),
            costs=EconomyCosts.from_dict(_as_dict(result.get("costs"))),
            total=tuple(
                EconomyLocationAmount.from_dict(_as_dict(item))
                for item in _as_list(result.get("total"))
            ),
            referral_url=_as_opt_str(result.get("referralUrl")),
        )


class EnergyInvoiceStatus(StrEnum):
    PAID = "Paid"
    UNPAID = "Unpaid"
    ERROR = "Error"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class EnergyInvoice:
    """Energy invoice entry from GET /api/v2/invoices/energy."""

    url: str | None
    cost: float
    sent_date: str | None
    due_date: str | None
    paid_date: str | None
    status: EnergyInvoiceStatus

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            url=_as_opt_str(data.get("url")),
            cost=_as_float(data.get("cost")),
            sent_date=_as_opt_str(data.get("sentDate")),
            due_date=_as_opt_str(data.get("dueDate")),
            paid_date=_as_opt_str(data.get("paidDate")),
            status=_parse_enum(
                EnergyInvoiceStatus, data.get("status"), EnergyInvoiceStatus.UNKNOWN
            ),
        )


# ---------------------------------------------------------------------------
# Performance & Insights
# ---------------------------------------------------------------------------


class PerformanceResolution(StrEnum):
    QUARTER_HOUR = "QuarterHour"
    HOUR = "Hour"
    DAY = "Day"
    MONTH = "Month"
    YEAR = "Year"


@dataclass(frozen=True, slots=True)
class PeriodSummaryBreakdown:
    id: str
    name: str
    amount: float
    unit: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            amount=_as_float(data.get("amount")),
            unit=_as_str(data.get("unit"), "kWh"),
        )


@dataclass(frozen=True, slots=True)
class PeriodSummaryRow:
    kind: str
    title: str
    total_value: float
    total_unit: str
    breakdown: tuple[PeriodSummaryBreakdown, ...] = ()
    info: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        total = _as_dict(data.get("total"))
        return cls(
            kind=_as_str(data.get("kind")),
            title=_as_str(data.get("title")),
            total_value=_as_float(total.get("value")),
            total_unit=_as_str(total.get("unit"), "kWh"),
            breakdown=tuple(
                PeriodSummaryBreakdown.from_dict(_as_dict(item))
                for item in _as_list(data.get("breakdown"))
            ),
            info=_as_opt_str(data.get("info")),
        )


@dataclass(frozen=True, slots=True)
class PeriodSummary:
    mode: str | None = None
    last_updated_at: str | None = None
    period: str | None = None
    period_start: str | None = None
    period_end: str | None = None
    title: str | None = None
    label: str | None = None
    summary: str | None = None
    rows: tuple[PeriodSummaryRow, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            mode=_as_opt_str(data.get("mode")),
            last_updated_at=_as_opt_str(data.get("lastUpdatedAt")),
            period=_as_opt_str(data.get("period")),
            period_start=_as_opt_str(data.get("periodStart")),
            period_end=_as_opt_str(data.get("periodEnd")),
            title=_as_opt_str(data.get("title")),
            label=_as_opt_str(data.get("label")),
            summary=_as_opt_str(data.get("summary")),
            rows=tuple(
                PeriodSummaryRow.from_dict(_as_dict(item))
                for item in _as_list(data.get("rows"))
            ),
        )


@dataclass(frozen=True, slots=True)
class LocationPerformanceOverview:
    """Location entry from GET /api/v4/performance-overview."""

    location_id: str
    location_name: str
    has_energy_contract: bool
    time_zone: str
    consumption_contract_id: str | None = None
    period_summary: PeriodSummary | None = None
    raw_performance: Mapping[str, Any] = field(default_factory=dict)

    @property
    def solar_production_today(self) -> float | None:
        """Return the Production row total value when present."""
        if self.period_summary is None:
            return None
        for row in self.period_summary.rows:
            if row.kind.lower() == "production":
                return row.total_value
        return None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        performance = _as_dict(data.get("performance"))
        summary_raw = performance.get("periodSummary")
        return cls(
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            has_energy_contract=_as_bool(data.get("hasEnergyContract")),
            time_zone=_as_str(data.get("timeZone")),
            consumption_contract_id=_as_opt_str(data.get("consumptionContractId")),
            period_summary=(
                PeriodSummary.from_dict(summary_raw)
                if isinstance(summary_raw, Mapping)
                else None
            ),
            raw_performance=dict(performance),
        )


@dataclass(frozen=True, slots=True)
class PerformanceMeasurement:
    timestamp: str
    spot_price_value: float | None = None
    spot_price_unit: str | None = None
    consumption_purchased: float | None = None
    consumption_consumed_production: float | None = None
    consumption_total: float | None = None
    production_sold: float | None = None
    production_consumed: float | None = None
    production_total: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        spot = _as_dict(data.get("spotPrice"))
        consumption = _as_dict(data.get("consumption"))
        production = _as_dict(data.get("production"))
        return cls(
            timestamp=_as_str(data.get("timestamp")),
            spot_price_value=_as_opt_float(spot.get("value")),
            spot_price_unit=_as_opt_str(spot.get("unit")),
            consumption_purchased=_as_opt_float(consumption.get("purchased")),
            consumption_consumed_production=_as_opt_float(
                consumption.get("consumedProduction")
            ),
            consumption_total=_as_opt_float(consumption.get("total")),
            production_sold=_as_opt_float(production.get("sold")),
            production_consumed=_as_opt_float(production.get("consumed")),
            production_total=_as_opt_float(production.get("total")),
        )


@dataclass(frozen=True, slots=True)
class LocationPerformanceDetails:
    """Performance details from GET /api/v5/dashboard/performance/details."""

    time_zone: str
    data: tuple[PerformanceMeasurement, ...] = ()
    id: str | None = None
    name: str | None = None
    has_consumption: bool | None = None
    has_production: bool | None = None
    has_consumption_and_production: bool | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        measurements = (
            _as_dict(data.get("measurements")) if "measurements" in data else data
        )
        return cls(
            time_zone=_as_str(measurements.get("timeZone")),
            data=tuple(
                PerformanceMeasurement.from_dict(_as_dict(item))
                for item in _as_list(measurements.get("data"))
            ),
            id=_as_opt_str(data.get("id")),
            name=_as_opt_str(data.get("name")),
            has_consumption=(
                data["hasConsumption"]
                if isinstance(data.get("hasConsumption"), bool)
                else None
            ),
            has_production=(
                data["hasProduction"]
                if isinstance(data.get("hasProduction"), bool)
                else None
            ),
            has_consumption_and_production=(
                data["hasConsumptionAndProduction"]
                if isinstance(data.get("hasConsumptionAndProduction"), bool)
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class PerformanceBreakdown:
    """V7 performance breakdown response."""

    location_id: str
    location_name: str
    time_zone: str
    from_time: str
    to_time: str
    resolution: str
    raw: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            time_zone=_as_str(data.get("timeZone")),
            from_time=_as_str(data.get("from")),
            to_time=_as_str(data.get("to")),
            resolution=_as_str(data.get("resolution")),
            raw=dict(data),
        )


@dataclass(frozen=True, slots=True)
class PerformanceTimeSeries:
    """V7 performance time series response."""

    location_id: str
    location_name: str
    time_zone: str
    from_time: str
    to_time: str
    resolution: str
    overall_state: str
    raw: Mapping[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        state = _as_dict(data.get("state"))
        return cls(
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            time_zone=_as_str(data.get("timeZone")),
            from_time=_as_str(data.get("from")),
            to_time=_as_str(data.get("to")),
            resolution=_as_str(data.get("resolution")),
            overall_state=_as_str(state.get("overall"), "Unknown"),
            raw=dict(data),
        )


@dataclass(frozen=True, slots=True)
class MonthlyInsights:
    """Monthly energy insights from GET /api/v1/insights/location/{locationId}."""

    location_id: str
    household_energy_spent_kwh: float | None = None
    comparable_households_energy_spent_kwh: float | None = None
    average_energy_price_per_kwh: float | None = None
    energy_spent_ratio: float | None = None
    money_difference: float | None = None
    explore_url: str | None = None
    description: str | None = None
    household_size: float | None = None
    comparable_households_size: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            location_id=_as_str(data.get("locationId")),
            household_energy_spent_kwh=_as_opt_float(
                data.get("householdEnergySpentkWh")
            ),
            comparable_households_energy_spent_kwh=_as_opt_float(
                data.get("comparableHouseholdsEnergySpentkWh")
            ),
            average_energy_price_per_kwh=_as_opt_float(
                data.get("averageEnergyPricePerkWh")
            ),
            energy_spent_ratio=_as_opt_float(data.get("energySpentRatio")),
            money_difference=_as_opt_float(data.get("moneyDifference")),
            explore_url=_as_opt_str(data.get("exploreUrl")),
            description=_as_opt_str(data.get("description")),
            household_size=_as_opt_float(data.get("householdSize")),
            comparable_households_size=_as_opt_float(
                data.get("comparableHouseholdsSize")
            ),
        )


# ---------------------------------------------------------------------------
# Electric Vehicles (v2)
# ---------------------------------------------------------------------------


class EvChargingStatus(StrEnum):
    UNKNOWN = "Unknown"
    NO_CONNECTION = "NoConnection"
    NOT_PLUGGED_IN = "NotPluggedIn"
    FULLY_CHARGED = "FullyCharged"
    CREATING_PLAN = "CreatingPlan"
    CHARGING = "Charging"
    SMART_CHARGING = "SmartCharging"
    PROTECTIVE_CHARGING = "ProtectiveCharging"
    ADAPTING_TO_PLAN = "AdaptingToPlan"
    STOPPING_CHARGE = "StoppingCharge"
    STARTING_CHARGE = "StartingCharge"
    SCHEDULED = "Scheduled"
    CHARGING_PAUSED = "ChargingPaused"
    AWAITING_SPOT_PRICES = "AwaitingSpotPrices"
    NO_POWER = "NoPower"
    FAULT = "Fault"


class EvSmartChargingState(StrEnum):
    UNKNOWN = "Unknown"
    ACTIVE = "Active"
    INACTIVE = "Inactive"
    OVERRIDDEN = "Overridden"


class EvSmartChargingWarning(StrEnum):
    UNKNOWN = "Unknown"
    SMART_CHARGING_NOT_SUPPORTED = "SmartChargingNotSupported"
    SMART_CHARGING_NOT_ENABLED = "SmartChargingNotEnabled"
    NOT_AT_A_SMART_CHARGING_LOCATION = "NotAtASmartChargingLocation"


class EvSessionStatus(StrEnum):
    UNKNOWN = "Unknown"
    FINISHED = "Finished"
    OVERRIDDEN = "Overridden"
    PROTECTIVE_CHARGING = "ProtectiveCharging"
    IN_PROGRESS = "InProgress"


class EvReliabilityLevel(StrEnum):
    POOR = "Poor"
    REDUCED = "Reduced"
    GOOD = "Good"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class AssetInterventionButton:
    title: str
    action: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            title=_as_str(data.get("title")),
            action=_as_str(data.get("action"), "Unknown"),
        )


@dataclass(frozen=True, slots=True)
class AssetIntervention:
    id: str
    title: str
    description: str
    button: AssetInterventionButton | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        btn_raw = data.get("button")
        return cls(
            id=_as_str(data.get("id")),
            title=_as_str(data.get("title")),
            description=_as_str(data.get("description")),
            button=(
                AssetInterventionButton.from_dict(btn_raw)
                if isinstance(btn_raw, Mapping)
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class VehicleStatus:
    max_battery_level: float | None
    battery_level: float | None
    range: float | None
    charge_limit: float | None
    charging_status: EvChargingStatus

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            max_battery_level=_as_opt_float(data.get("maxBatteryLevel")),
            battery_level=_as_opt_float(data.get("batteryLevel")),
            range=_as_opt_float(data.get("range")),
            charge_limit=_as_opt_float(data.get("chargeLimit")),
            charging_status=_parse_enum(
                EvChargingStatus,
                data.get("chargingStatus"),
                EvChargingStatus.UNKNOWN,
            ),
        )


@dataclass(frozen=True, slots=True)
class VehicleFeatures:
    charging: bool = False
    smart_charging: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            charging=_as_bool(data.get("charging")),
            smart_charging=_as_bool(data.get("smartCharging")),
        )


@dataclass(frozen=True, slots=True)
class SmartChargingStatus:
    smart_charging_status: EvSmartChargingState
    daily_deadline: str | None = None
    daily_deadline_datetime: str | None = None
    is_charging: bool = False
    protective_charge_limit: float | None = None
    warning: EvSmartChargingWarning | None = None
    daily_deadline_formatted: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        raw_warning = data.get("warning")
        warning = (
            _parse_enum(
                EvSmartChargingWarning, raw_warning, EvSmartChargingWarning.UNKNOWN
            )
            if raw_warning is not None
            else None
        )
        return cls(
            smart_charging_status=_parse_enum(
                EvSmartChargingState,
                data.get("smartChargingStatus"),
                EvSmartChargingState.UNKNOWN,
            ),
            daily_deadline=_as_opt_str(data.get("dailyDeadline")),
            daily_deadline_datetime=_as_opt_str(data.get("dailyDeadlineDateTime")),
            is_charging=_as_bool(data.get("isCharging")),
            protective_charge_limit=_as_opt_float(data.get("protectiveChargeLimit")),
            warning=warning,
            daily_deadline_formatted=_as_opt_str(data.get("dailyDeadlineFormatted")),
        )


@dataclass(frozen=True, slots=True)
class EvSession:
    date: str
    location: str | None
    session_type: str
    energy_in_kwh: float
    cost: float
    savings: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            date=_as_str(data.get("date")),
            location=_as_opt_str(data.get("location")),
            session_type=_as_str(data.get("sessionType"), "Unknown"),
            energy_in_kwh=_as_float(data.get("energyInKwh")),
            cost=_as_float(data.get("cost")),
            savings=_as_float(data.get("savings")),
        )


@dataclass(frozen=True, slots=True)
class EvSummary:
    energy_in_kwh: float
    charging_time_in_hours: float
    savings: float

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            energy_in_kwh=_as_float(data.get("energyInKwh")),
            charging_time_in_hours=_as_float(data.get("chargingTimeInHours")),
            savings=_as_float(data.get("savings")),
        )


@dataclass(frozen=True, slots=True)
class EvCurrentSessionEstimates:
    estimated_energy: float | None = None
    estimated_cost: float | None = None
    estimated_savings: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            estimated_energy=_as_opt_float(data.get("estimatedEnergy")),
            estimated_cost=_as_opt_float(data.get("estimatedCost")),
            estimated_savings=_as_opt_float(data.get("estimatedSavings")),
        )


@dataclass(frozen=True, slots=True)
class EvCurrentSessionDuration:
    hours: int = 0
    minutes: int = 0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            hours=_as_int(data.get("hours")),
            minutes=_as_int(data.get("minutes")),
        )


@dataclass(frozen=True, slots=True)
class EvCurrentSessionSchedule:
    estimated_to_finish_at: str | None = None
    estimated_duration: EvCurrentSessionDuration | None = None
    start_time: str | None = None
    end_time: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        dur_raw = data.get("estimatedDuration")
        return cls(
            estimated_to_finish_at=_as_opt_str(data.get("estimatedToFinishAt")),
            estimated_duration=(
                EvCurrentSessionDuration.from_dict(dur_raw)
                if isinstance(dur_raw, Mapping)
                else None
            ),
            start_time=_as_opt_str(data.get("startTime")),
            end_time=_as_opt_str(data.get("endTime")),
        )


@dataclass(frozen=True, slots=True)
class EvCurrentSession:
    status: EvSessionStatus
    estimates: EvCurrentSessionEstimates | None = None
    schedule: EvCurrentSessionSchedule | None = None
    plugged_in_at: str | None = None
    plugged_in_display_date: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        est_raw = data.get("estimates")
        sched_raw = data.get("schedule")
        return cls(
            status=_parse_enum(
                EvSessionStatus, data.get("status"), EvSessionStatus.UNKNOWN
            ),
            estimates=(
                EvCurrentSessionEstimates.from_dict(est_raw)
                if isinstance(est_raw, Mapping)
                else None
            ),
            schedule=(
                EvCurrentSessionSchedule.from_dict(sched_raw)
                if isinstance(sched_raw, Mapping)
                else None
            ),
            plugged_in_at=_as_opt_str(data.get("pluggedInAt")),
            plugged_in_display_date=_as_opt_str(data.get("pluggedInDisplayDate")),
        )


@dataclass(frozen=True, slots=True)
class VehicleDetails:
    """EV details from GET /api/v2/electric-vehicle/{vehicleId}/details and WS."""

    id: str
    name: str
    vehicle_status: VehicleStatus
    image: str | None = None
    sessions: tuple[EvSession, ...] = ()
    summary: EvSummary | None = None
    current_session: EvCurrentSession | None = None
    vehicle_features: VehicleFeatures = field(default_factory=VehicleFeatures)
    smart_charging_status: SmartChargingStatus | None = None
    reliability_level: EvReliabilityLevel = EvReliabilityLevel.UNKNOWN
    has_connected_charger: bool = False
    intervention: AssetIntervention | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        summary_raw = data.get("summary")
        session_raw = data.get("currentSession")
        smart_raw = data.get("smartChargingStatus")
        interv_raw = data.get("intervention")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            vehicle_status=VehicleStatus.from_dict(_as_dict(data.get("vehicleStatus"))),
            image=_as_opt_str(data.get("image")),
            sessions=tuple(
                EvSession.from_dict(_as_dict(item))
                for item in _as_list(data.get("sessions"))
            ),
            summary=(
                EvSummary.from_dict(summary_raw)
                if isinstance(summary_raw, Mapping)
                else None
            ),
            current_session=(
                EvCurrentSession.from_dict(session_raw)
                if isinstance(session_raw, Mapping)
                else None
            ),
            vehicle_features=VehicleFeatures.from_dict(
                _as_dict(data.get("vehicleFeatures"))
            ),
            smart_charging_status=(
                SmartChargingStatus.from_dict(smart_raw)
                if isinstance(smart_raw, Mapping)
                else None
            ),
            reliability_level=_parse_enum(
                EvReliabilityLevel,
                data.get("reliabilityLevel"),
                EvReliabilityLevel.UNKNOWN,
            ),
            has_connected_charger=_as_bool(data.get("hasConnectedCharger")),
            intervention=(
                AssetIntervention.from_dict(interv_raw)
                if isinstance(interv_raw, Mapping)
                else None
            ),
        )


@dataclass(frozen=True, slots=True)
class SmartChargingLocation:
    smart_charging_location_id: str
    display_name: str
    latitude: float | None = None
    longitude: float | None = None
    matched_location_id: str | None = None
    matched_location_display_name: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            smart_charging_location_id=_as_str(data.get("smartChargingLocationId")),
            display_name=_as_str(data.get("displayName")),
            latitude=_as_opt_float(data.get("latitude")),
            longitude=_as_opt_float(data.get("longitude")),
            matched_location_id=_as_opt_str(data.get("matchedLocationId")),
            matched_location_display_name=_as_opt_str(
                data.get("matchedLocationDisplayName")
            ),
        )


# ---------------------------------------------------------------------------
# EV Chargers (v1)
# ---------------------------------------------------------------------------


class EvChargerStatus(StrEnum):
    UNPLUGGED = "Unplugged"
    IDLE = "Idle"
    CHARGING = "Charging"
    FAULT = "Fault"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class EvChargerDetails:
    """EV charger details from GET /api/v1/ev-charger/{chargerId}/details."""

    id: str
    name: str
    location_name: str | None
    location_id: str | None
    image: str | None
    status: EvChargerStatus
    intervention: AssetIntervention | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        interv_raw = data.get("intervention")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            location_name=_as_opt_str(data.get("locationName")),
            location_id=_as_opt_str(data.get("locationId")),
            image=_as_opt_str(data.get("image")),
            status=_parse_enum(
                EvChargerStatus, data.get("status"), EvChargerStatus.UNKNOWN
            ),
            intervention=(
                AssetIntervention.from_dict(interv_raw)
                if isinstance(interv_raw, Mapping)
                else None
            ),
        )


# ---------------------------------------------------------------------------
# Heat Pumps (v1)
# ---------------------------------------------------------------------------


class HeatPumpStatus(StrEnum):
    CONNECTED = "Connected"
    OPTIMIZING = "Optimizing"
    OFFLINE = "Offline"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class HeatPumpSpotPrice:
    value: float | None
    rating: str | None
    unit: str
    time: str | None
    fill: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            value=_as_opt_float(data.get("value")),
            rating=_as_opt_str(data.get("rating")),
            unit=_as_str(data.get("unit"), "öre/kWh"),
            time=_as_opt_str(data.get("time")),
            fill=_as_opt_float(data.get("fill")),
        )


@dataclass(frozen=True, slots=True)
class HeatPumpDetails:
    """Heat pump details from GET /api/v1/heat-pump/{heatPumpId}."""

    id: str
    name: str
    location_id: str
    location_name: str
    status: HeatPumpStatus
    image_url: str | None = None
    control_on_spot_price: bool = False
    spot_price_factor_index: float | None = None
    inside_temp: float | None = None
    target_inside_temp: float | None = None
    outside_temp: float | None = None
    humidity: float | None = None
    spot_price: HeatPumpSpotPrice | None = None
    manufacturer: str | None = None
    model: str | None = None
    heating_type: str | None = None
    has_energy_contract: bool = False
    is_offline: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        spot_raw = data.get("spotprice")
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            location_id=_as_str(data.get("locationId")),
            location_name=_as_str(data.get("locationName")),
            status=_parse_enum(
                HeatPumpStatus, data.get("status"), HeatPumpStatus.UNKNOWN
            ),
            image_url=_as_opt_str(data.get("imageUrl")),
            control_on_spot_price=_as_bool(data.get("controlOnSpotPrice")),
            spot_price_factor_index=_as_opt_float(data.get("spotPriceFactorIndex")),
            inside_temp=_as_opt_float(data.get("insideTemp")),
            target_inside_temp=_as_opt_float(data.get("targetInsideTemp")),
            outside_temp=_as_opt_float(data.get("outsideTemp")),
            humidity=_as_opt_float(data.get("humidity")),
            spot_price=(
                HeatPumpSpotPrice.from_dict(spot_raw)
                if isinstance(spot_raw, Mapping)
                else None
            ),
            manufacturer=_as_opt_str(data.get("manufacturer")),
            model=_as_opt_str(data.get("model")),
            heating_type=_as_opt_str(data.get("heatingType")),
            has_energy_contract=_as_bool(data.get("hasEnergyContract")),
            is_offline=_as_bool(data.get("isOffline")),
        )


# ---------------------------------------------------------------------------
# Household Sharing, Activity Feed & Alerts
# ---------------------------------------------------------------------------


@dataclass(frozen=True, slots=True)
class HouseholdRelation:
    user_id: str
    user_name: str
    shared_asset_count: int

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            user_id=_as_str(data.get("userId")),
            user_name=_as_str(data.get("userName")),
            shared_asset_count=_as_int(data.get("sharedAssetCount")),
        )


@dataclass(frozen=True, slots=True)
class HouseholdInvitation:
    invitation_id: str
    user_name: str
    user_email: str

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            invitation_id=_as_str(data.get("invitationId")),
            user_name=_as_str(data.get("userName")),
            user_email=_as_str(data.get("userEmail")),
        )


@dataclass(frozen=True, slots=True)
class HouseholdGroup:
    relations: tuple[HouseholdRelation, ...] = ()
    invitations: tuple[HouseholdInvitation, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            relations=tuple(
                HouseholdRelation.from_dict(_as_dict(item))
                for item in _as_list(data.get("relations"))
            ),
            invitations=tuple(
                HouseholdInvitation.from_dict(_as_dict(item))
                for item in _as_list(data.get("invitations"))
            ),
        )


@dataclass(frozen=True, slots=True)
class Households:
    """Household sharing info from REST and v1/ws/shared-assets."""

    my_household: HouseholdGroup = field(default_factory=HouseholdGroup)
    shared_with_me: HouseholdGroup = field(default_factory=HouseholdGroup)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            my_household=HouseholdGroup.from_dict(_as_dict(data.get("myHousehold"))),
            shared_with_me=HouseholdGroup.from_dict(_as_dict(data.get("sharedWithMe"))),
        )


@dataclass(frozen=True, slots=True)
class ActivityItem:
    id: str
    category: str
    date: str
    title: str
    description: str
    icon: str | None = None
    action: str | None = None
    viewed: bool = False

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            category=_as_str(data.get("category")),
            date=_as_str(data.get("date")),
            title=_as_str(data.get("title")),
            description=_as_str(data.get("description")),
            icon=_as_opt_str(data.get("icon")),
            action=_as_opt_str(data.get("action")),
            viewed=_as_bool(data.get("viewed")),
        )


@dataclass(frozen=True, slots=True)
class ActivityPage:
    items: tuple[ActivityItem, ...] = ()
    next_page_start: str | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            items=tuple(
                ActivityItem.from_dict(_as_dict(item))
                for item in _as_list(data.get("items"))
            ),
            next_page_start=_as_opt_str(data.get("nextPageStart")),
        )


@dataclass(frozen=True, slots=True)
class ActivityLocationFeed:
    id: str
    name: str
    activity: ActivityPage = field(default_factory=ActivityPage)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            id=_as_str(data.get("id")),
            name=_as_str(data.get("name")),
            activity=ActivityPage.from_dict(_as_dict(data.get("activity"))),
        )


@dataclass(frozen=True, slots=True)
class ActivityFeed:
    all: ActivityPage = field(default_factory=ActivityPage)
    locations: tuple[ActivityLocationFeed, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        return cls(
            all=ActivityPage.from_dict(_as_dict(data.get("all"))),
            locations=tuple(
                ActivityLocationFeed.from_dict(_as_dict(item))
                for item in _as_list(data.get("locations"))
            ),
        )


@dataclass(frozen=True, slots=True)
class AppAlert:
    id: str
    banner_text: str | None = None
    banner_button: str | None = None
    dialog_title: str | None = None
    dialog_description: str | None = None
    dialog_bullet_points: tuple[str, ...] = ()
    dialog_button_text: str | None = None
    tabs: tuple[str, ...] = ()

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> Self:
        banner = _as_dict(data.get("banner"))
        dialog = _as_dict(data.get("dialog"))
        return cls(
            id=_as_str(data.get("id")),
            banner_text=_as_opt_str(banner.get("text")),
            banner_button=_as_opt_str(banner.get("button")),
            dialog_title=_as_opt_str(dialog.get("title")),
            dialog_description=_as_opt_str(dialog.get("description")),
            dialog_bullet_points=tuple(
                str(item) for item in _as_list(dialog.get("bulletPoints"))
            ),
            dialog_button_text=_as_opt_str(dialog.get("buttonText")),
            tabs=tuple(str(item) for item in _as_list(data.get("tabs"))),
        )


# ---------------------------------------------------------------------------
# WebSocket Envelope
# ---------------------------------------------------------------------------


class WebSocketEventType(StrEnum):
    KEEP_ALIVE = "KeepAlive"
    BADGES_UPDATED = "BadgesUpdated"
    LIVE_DATA = "LiveData"
    SHARED_ASSETS_UPDATED = "SharedAssetsUpdated"
    VEHICLE_DETAILS_UPDATED = "VehicleDetailsUpdated"
    UNKNOWN = "Unknown"


@dataclass(frozen=True, slots=True)
class WebSocketMessage[T]:
    """Generic WebSocket CloudEvent-like envelope."""

    id: str
    type: WebSocketEventType
    data: T
    time: str
    data_content_type: str
    source: str
    trace_parent: str | None = None
