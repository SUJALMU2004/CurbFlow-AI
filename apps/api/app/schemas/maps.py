from pydantic import BaseModel


class MapProviderStatusResponse(BaseModel):
    provider: str
    configured: bool
    message: str


class MapTokenResponse(BaseModel):
    provider: str
    configured: bool
    access_token: str | None = None
    expires_at: str | None = None
    message: str | None = None
    deprecated: bool = False
