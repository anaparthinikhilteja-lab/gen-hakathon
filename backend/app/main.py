import asyncio
from contextlib import asynccontextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from app.api import (
    routes_agents,
    routes_analytics,
    routes_approvals,
    routes_auth,
    routes_dashboard,
    routes_emergencies,
    routes_inventory,
    routes_orders,
    routes_vehicles,
    routes_ws,
)
from app.config import get_settings
from app.db.database import SessionLocal, init_db
from app.db.seed_data import seed_database
from app.services.simulation import advance_simulation_tick

settings = get_settings()


async def _simulation_loop() -> None:
    while True:
        await asyncio.sleep(settings.simulation_tick_seconds)
        db = SessionLocal()
        try:
            tick = advance_simulation_tick(db)
            if tick["moved_vehicles"] or tick["completed_orders"]:
                await routes_ws.ws_manager.broadcast("simulation_tick", tick)
        except Exception:
            pass
        finally:
            db.close()


@asynccontextmanager
async def lifespan(_: FastAPI):
    init_db()
    db = SessionLocal()
    try:
        seed_database(db)
    finally:
        db.close()

    sim_task = asyncio.create_task(_simulation_loop())
    try:
        yield
    finally:
        sim_task.cancel()
        try:
            await sim_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Autonomous multi-agent emergency response and relief supply chain logistics platform.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(routes_auth.router)
app.include_router(routes_dashboard.router)
app.include_router(routes_emergencies.router)
app.include_router(routes_inventory.router)
app.include_router(routes_vehicles.router)
app.include_router(routes_orders.router)
app.include_router(routes_agents.router)
app.include_router(routes_approvals.router)
app.include_router(routes_analytics.router)
app.include_router(routes_ws.router)


@app.get("/api/health")
def health_check() -> dict[str, str]:
    return {"status": "healthy", "service": "aegis-swarm-backend"}


# Serve built frontend bundle when available (enables unified single-port deployment)
_frontend_dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
if _frontend_dist.exists():
    _assets_dir = _frontend_dist / "assets"
    if _assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(_assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not Found")
        candidate = _frontend_dist / full_path
        if full_path and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(_frontend_dist / "index.html"))
