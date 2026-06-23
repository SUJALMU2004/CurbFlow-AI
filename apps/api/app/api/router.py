from fastapi import APIRouter

from app.api.routes import (
    corridors,
    data_quality,
    datasets,
    health,
    hidden_bottlenecks,
    enforcement_planner,
    hotspots,
    maps,
    overview,
    predictions,
    processing_jobs,
    reports,
)

api_router = APIRouter()
api_router.include_router(health.router, tags=["health"])
api_router.include_router(overview.router, tags=["overview"])
api_router.include_router(maps.router, prefix="/maps", tags=["maps"])
api_router.include_router(datasets.router, prefix="/datasets", tags=["datasets"])
api_router.include_router(hotspots.router, prefix="/hotspots", tags=["hotspots"])
api_router.include_router(hidden_bottlenecks.router, prefix="/hidden-bottlenecks", tags=["hidden-bottlenecks"])
api_router.include_router(corridors.router, prefix="/corridors", tags=["corridors"])
api_router.include_router(data_quality.router, tags=["data-quality"])
api_router.include_router(processing_jobs.router, prefix="/processing-jobs", tags=["processing-jobs"])
api_router.include_router(predictions.router, tags=["predictions"])
api_router.include_router(enforcement_planner.router, tags=["enforcement-planner"])
api_router.include_router(reports.router, tags=["reports"])
