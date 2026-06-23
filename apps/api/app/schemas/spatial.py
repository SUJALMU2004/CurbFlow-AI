from uuid import UUID

from pydantic import BaseModel


class SpatialGenerationResponse(BaseModel):
    dataset_id: UUID
    status: str
    junction_hotspots: int
    hidden_bottlenecks: int
    corridors: int
    critical_hotspots: int
    high_hotspots: int
    message: str
