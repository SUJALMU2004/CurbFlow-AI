# Mappls Integration

MapmyIndia / Mappls is the only visible map provider for CurbFlow AI.

Do not use the following as visible map providers:

- OpenStreetMap
- Google Maps
- Mapbox
- Leaflet

## Phase 3 Static-Key Model

Phase 3 uses Mappls Web JS with a static key passed as `access_token` in the SDK URL:

```txt
https://sdk.mappls.com/map/sdk/web?v=3.0&layer=vector&access_token=<STATIC_KEY>
```

Backend settings:

```txt
MAPPLS_STATIC_KEY=
MAPPLS_WEB_SDK_VERSION=3.0
MAPPLS_MAP_LAYER=vector
```

Frontend settings:

```txt
NEXT_PUBLIC_MAPPLS_STATIC_KEY=
NEXT_PUBLIC_MAPPLS_WEB_SDK_VERSION=3.0
NEXT_PUBLIC_MAPPLS_MAP_LAYER=vector
```

Do not put Mappls client secrets in frontend environment variables.

## Backend API

The frontend may call:

```txt
GET /api/v1/maps/provider
GET /api/v1/maps/config
GET /api/v1/maps/hotspots.geojson
GET /api/v1/maps/hidden-bottlenecks.geojson
GET /api/v1/maps/corridors.geojson
GET /api/v1/maps/heatmap
```

`GET /api/v1/maps/token` remains only for compatibility and returns a deprecated response. It does not expose secrets.

## Current Behavior

If `NEXT_PUBLIC_MAPPLS_STATIC_KEY` is missing, the frontend renders a graceful missing-key state and keeps `Powered by Mappls` visible.

If a key is configured, the frontend loads Mappls Web JS client-side only, initializes `mappls.Map`, and overlays aggregate hotspot/corridor data with Mappls markers or polygons.

## Data Handling

Do not upload evaluator CSV files or raw cleaned violation rows to Mappls.

The backend serves compact aggregate map layers:

- junction hotspot points
- hidden bottleneck grid polygons
- corridor centroid points
- heatmap aggregate points
