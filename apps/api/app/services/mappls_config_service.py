from app.config import get_settings
from app.schemas.map_layers import MapConfigResponse
from app.schemas.maps import MapProviderStatusResponse, MapTokenResponse


class MapplsConfigService:
    def __init__(self) -> None:
        self.settings = get_settings()

    def static_key_available(self) -> bool:
        return bool(self.settings.MAPPLS_STATIC_KEY.strip())

    def provider_status(self) -> MapProviderStatusResponse:
        configured = self.static_key_available()
        return MapProviderStatusResponse(
            provider=self.settings.MAP_PROVIDER,
            configured=configured,
            message=(
                "Mappls static key is configured"
                if configured
                else "Mappls static key is not configured"
            ),
        )

    def map_config(self) -> MapConfigResponse:
        configured = self.static_key_available()
        return MapConfigResponse(
            provider=self.settings.MAP_PROVIDER,
            configured=configured,
            sdkVersion=self.settings.MAPPLS_WEB_SDK_VERSION,
            layer=self.settings.MAPPLS_MAP_LAYER,
            staticKeyAvailable=configured,
            message=(
                "Mappls static key configured"
                if configured
                else "Mappls static key is not configured. Add NEXT_PUBLIC_MAPPLS_STATIC_KEY in apps/web/.env.local."
            ),
        )

    def deprecated_token_response(self) -> MapTokenResponse:
        return MapTokenResponse(
            provider=self.settings.MAP_PROVIDER,
            configured=False,
            access_token=None,
            expires_at=None,
            deprecated=True,
            message="Mappls Web JS uses static key configuration. Use /maps/config.",
        )
