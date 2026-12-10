from datetime import datetime
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


UserRole = Literal[
    "emergency_admin",
    "logistics_manager",
    "supplier",
    "driver",
    "emergency_officer",
]

SeverityLevel = Literal["critical", "high", "moderate", "low"]
OrderPriority = Literal["critical", "high", "medium", "low"]


class LoginRequest(BaseModel):
    role: Optional[UserRole] = None
    username: Optional[str] = None


class UserProfile(BaseModel):
    id: str
    username: str
    full_name: str
    role: UserRole
    email: str
    assigned_entity_id: Optional[str] = None


class LoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserProfile
    permissions: list[str]


class OrderItemRequest(BaseModel):
    item_id: str
    quantity_requested: int = Field(gt=0)


class CreateReliefOrderRequest(BaseModel):
    region_id: str
    destination_name: str = Field(min_length=2, max_length=128)
    destination_type: Literal["hospital", "shelter", "distribution_camp", "community_hub"] = "shelter"
    dest_lat: Optional[float] = None
    dest_lng: Optional[float] = None
    priority: OrderPriority = "high"
    items: list[OrderItemRequest] = Field(min_length=1)
    auto_orchestrate: bool = True


class UpdateInventoryRequest(BaseModel):
    quantity_available: int = Field(ge=0)
    reorder_point: Optional[int] = Field(default=None, ge=0)


class CreateVehicleRequest(BaseModel):
    callsign: str = Field(min_length=3, max_length=32)
    vehicle_type: Literal["heavy_truck", "high_clearance_4x4", "medical_van", "amphibious_carrier", "cargo_drone"]
    capacity_kg: int = Field(gt=100, le=50000)
    clearance_m: float = Field(gt=0.1, le=100.0)
    driver_name: str = Field(min_length=2, max_length=128)
    driver_phone: str = Field(min_length=5, max_length=32)
    home_warehouse_id: str


class UpdateVehicleStatusRequest(BaseModel):
    status: Literal["available", "assigned", "en_route", "unloading", "maintenance", "rerouting", "delivered"]
    note: Optional[str] = None


class AssignOrderRequest(BaseModel):
    vehicle_id: str
    warehouse_id: Optional[str] = None


class ApprovalDecisionRequest(BaseModel):
    decision: Literal["approved", "rejected"]
    note: Optional[str] = None


class RoadStatusUpdateRequest(BaseModel):
    status: Literal["clear", "congested", "flooded", "blocked", "restricted"]
    flood_depth_m: Optional[float] = Field(default=None, ge=0.0, le=15.0)


class ScenarioInjectRequest(BaseModel):
    scenario_type: Literal[
        "flash_flood_bridge_collapse",
        "cyclone_intensification",
        "earthquake_aftershock",
        "medical_surge",
        "reset_baseline",
    ]
    region_id: Optional[str] = None


class RouteCalculationRequest(BaseModel):
    origin_lat: float
    origin_lng: float
    dest_lat: float
    dest_lng: float
    vehicle_clearance_m: float = 0.5


class DashboardSummary(BaseModel):
    total_active_emergencies: int
    affected_regions_count: int
    available_supply_units: int
    low_stock_alerts: int
    active_delivery_vehicles: int
    total_vehicles: int
    pending_relief_orders: int
    completed_deliveries: int
    critical_alerts_count: int
    pending_human_approvals: int
    simulation_mode: str = "SIMULATED_SANDBOX"
    redis_mode: str = "in_memory_fallback"
    weather_mode: str = "hybrid_open_meteo_simulated"
    last_swarm_run_at: Optional[datetime] = None


class GenericMessageResponse(BaseModel):
    status: str
    message: str
    data: dict[str, Any] = Field(default_factory=dict)
