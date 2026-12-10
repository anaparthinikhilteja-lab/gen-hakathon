from datetime import datetime, timezone
from typing import Any, Optional
from sqlalchemy import Boolean, DateTime, Float, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column
from app.db.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    username: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(128))
    role: Mapped[str] = mapped_column(String(32), index=True)
    email: Mapped[str] = mapped_column(String(128))
    assigned_entity_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DisasterRegion(Base):
    __tablename__ = "disaster_regions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    hazard_type: Mapped[str] = mapped_column(String(32))
    severity: Mapped[str] = mapped_column(String(16))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    radius_km: Mapped[float] = mapped_column(Float, default=12.0)
    population: Mapped[int] = mapped_column(Integer)
    vulnerable_population: Mapped[int] = mapped_column(Integer, default=0)
    critical_facilities_count: Mapped[int] = mapped_column(Integer, default=1)
    rainfall_mm_hr: Mapped[float] = mapped_column(Float, default=0.0)
    flood_level_m: Mapped[float] = mapped_column(Float, default=0.0)
    wind_speed_kmh: Mapped[float] = mapped_column(Float, default=0.0)
    seismic_magnitude: Mapped[float] = mapped_column(Float, default=0.0)
    status: Mapped[str] = mapped_column(String(24), default="active")
    telemetry_source: Mapped[str] = mapped_column(String(32), default="simulated")
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class EmergencyAlert(Base):
    __tablename__ = "emergency_alerts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    region_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("disaster_regions.id", ondelete="CASCADE"), nullable=True)
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(16))
    category: Mapped[str] = mapped_column(String(32))
    source_agent: Mapped[str] = mapped_column(String(64), default="Emergency Monitoring Agent")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    acknowledged: Mapped[bool] = mapped_column(Boolean, default=False)
    execution_mode: Mapped[str] = mapped_column(String(32), default="simulated")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Warehouse(Base):
    __tablename__ = "warehouses"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    code: Mapped[str] = mapped_column(String(24), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    region_name: Mapped[str] = mapped_column(String(128))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    capacity_units: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(String(24), default="operational")


class Supplier(Base):
    __tablename__ = "suppliers"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    category_focus: Mapped[str] = mapped_column(String(128))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)
    reliability_score: Mapped[float] = mapped_column(Float, default=0.95)
    lead_time_hours: Mapped[float] = mapped_column(Float, default=4.0)
    contact_email: Mapped[str] = mapped_column(String(128))
    status: Mapped[str] = mapped_column(String(24), default="active")


class SupplyItem(Base):
    __tablename__ = "supply_items"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    sku: Mapped[str] = mapped_column(String(32), unique=True)
    name: Mapped[str] = mapped_column(String(128))
    category: Mapped[str] = mapped_column(String(32))
    unit: Mapped[str] = mapped_column(String(32))
    unit_weight_kg: Mapped[float] = mapped_column(Float)
    per_person_daily_rate: Mapped[float] = mapped_column(Float)
    critical_threshold: Mapped[int] = mapped_column(Integer)


class InventoryRecord(Base):
    __tablename__ = "inventory_records"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    warehouse_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("warehouses.id", ondelete="CASCADE"), nullable=True)
    supplier_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("suppliers.id", ondelete="CASCADE"), nullable=True)
    item_id: Mapped[str] = mapped_column(String(64), ForeignKey("supply_items.id", ondelete="CASCADE"))
    quantity_available: Mapped[int] = mapped_column(Integer, default=0)
    reserved_quantity: Mapped[int] = mapped_column(Integer, default=0)
    reorder_point: Mapped[int] = mapped_column(Integer, default=150)
    last_updated: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class RoadNode(Base):
    __tablename__ = "road_nodes"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    node_type: Mapped[str] = mapped_column(String(32))
    latitude: Mapped[float] = mapped_column(Float)
    longitude: Mapped[float] = mapped_column(Float)


class RoadSegment(Base):
    __tablename__ = "road_segments"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(128))
    from_node_id: Mapped[str] = mapped_column(String(64), ForeignKey("road_nodes.id"))
    to_node_id: Mapped[str] = mapped_column(String(64), ForeignKey("road_nodes.id"))
    distance_km: Mapped[float] = mapped_column(Float)
    base_speed_kmh: Mapped[float] = mapped_column(Float, default=55.0)
    status: Mapped[str] = mapped_column(String(24), default="clear")
    hazard_penalty: Mapped[float] = mapped_column(Float, default=1.0)
    flood_depth_m: Mapped[float] = mapped_column(Float, default=0.0)
    waypoints_json: Mapped[list[Any]] = mapped_column(JSON, default=list)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class Vehicle(Base):
    __tablename__ = "vehicles"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    callsign: Mapped[str] = mapped_column(String(32), unique=True)
    vehicle_type: Mapped[str] = mapped_column(String(32))
    capacity_kg: Mapped[int] = mapped_column(Integer)
    clearance_m: Mapped[float] = mapped_column(Float, default=0.4)
    driver_name: Mapped[str] = mapped_column(String(128))
    driver_phone: Mapped[str] = mapped_column(String(32))
    home_warehouse_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("warehouses.id"), nullable=True)
    current_lat: Mapped[float] = mapped_column(Float)
    current_lng: Mapped[float] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(24), default="available")
    active_order_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    route_waypoints_json: Mapped[list[Any]] = mapped_column(JSON, default=list)
    route_progress_pct: Mapped[float] = mapped_column(Float, default=0.0)
    fuel_pct: Mapped[float] = mapped_column(Float, default=95.0)
    eta_minutes: Mapped[int] = mapped_column(Integer, default=0)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)


class ReliefOrder(Base):
    __tablename__ = "relief_orders"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    order_code: Mapped[str] = mapped_column(String(32), unique=True)
    region_id: Mapped[str] = mapped_column(String(64), ForeignKey("disaster_regions.id"))
    destination_name: Mapped[str] = mapped_column(String(128))
    destination_type: Mapped[str] = mapped_column(String(32))
    dest_lat: Mapped[float] = mapped_column(Float)
    dest_lng: Mapped[float] = mapped_column(Float)
    priority: Mapped[str] = mapped_column(String(16))
    status: Mapped[str] = mapped_column(String(32))
    items_json: Mapped[list[Any]] = mapped_column(JSON, default=list)
    total_weight_kg: Mapped[float] = mapped_column(Float, default=0.0)
    source_warehouse_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("warehouses.id"), nullable=True)
    source_supplier_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("suppliers.id"), nullable=True)
    assigned_vehicle_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("vehicles.id"), nullable=True)
    route_segment_ids_json: Mapped[list[Any]] = mapped_column(JSON, default=list)
    route_waypoints_json: Mapped[list[Any]] = mapped_column(JSON, default=list)
    estimated_distance_km: Mapped[float] = mapped_column(Float, default=0.0)
    estimated_duration_min: Mapped[int] = mapped_column(Integer, default=0)
    execution_mode: Mapped[str] = mapped_column(String(32), default="simulated")
    created_by_role: Mapped[str] = mapped_column(String(32), default="emergency_officer")
    approved_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    delivered_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class HumanApproval(Base):
    __tablename__ = "human_approvals"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    action_type: Mapped[str] = mapped_column(String(32))
    title: Mapped[str] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(Text)
    impact_level: Mapped[str] = mapped_column(String(16))
    requested_by_agent: Mapped[str] = mapped_column(String(64))
    related_order_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    related_warehouse_id: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    status: Mapped[str] = mapped_column(String(16), default="pending")
    decision_by: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    decision_note: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    decided_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentState(Base):
    __tablename__ = "agent_states"

    agent_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(64))
    role_summary: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String(24), default="idle")
    current_task: Mapped[str] = mapped_column(Text, default="Standby")
    tasks_completed: Mapped[int] = mapped_column(Integer, default=0)
    warnings_count: Mapped[int] = mapped_column(Integer, default=0)
    last_run_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class AgentMessage(Base):
    __tablename__ = "agent_messages"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workflow_run_id: Mapped[str] = mapped_column(String(64))
    sender_agent: Mapped[str] = mapped_column(String(64))
    receiver_agent: Mapped[str] = mapped_column(String(64))
    message_type: Mapped[str] = mapped_column(String(32))
    summary: Mapped[str] = mapped_column(Text)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence: Mapped[float] = mapped_column(Float, default=0.92)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class AgentDecision(Base):
    __tablename__ = "agent_decisions"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    workflow_run_id: Mapped[str] = mapped_column(String(64))
    agent_name: Mapped[str] = mapped_column(String(64))
    decision_title: Mapped[str] = mapped_column(String(200))
    reasoning: Mapped[str] = mapped_column(Text)
    factors_json: Mapped[dict[str, Any]] = mapped_column(JSON, default=dict)
    confidence_score: Mapped[float] = mapped_column(Float, default=0.92)
    execution_mode: Mapped[str] = mapped_column(String(32), default="simulated")
    status: Mapped[str] = mapped_column(String(24), default="executed")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class DemandForecast(Base):
    __tablename__ = "demand_forecasts"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    region_id: Mapped[str] = mapped_column(String(64), ForeignKey("disaster_regions.id", ondelete="CASCADE"))
    item_id: Mapped[str] = mapped_column(String(64), ForeignKey("supply_items.id", ondelete="CASCADE"))
    predicted_24h_need: Mapped[int] = mapped_column(Integer)
    predicted_72h_need: Mapped[int] = mapped_column(Integer)
    current_regional_stock: Mapped[int] = mapped_column(Integer)
    hours_until_stockout: Mapped[float] = mapped_column(Float)
    priority_score: Mapped[float] = mapped_column(Float)
    rationale: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
