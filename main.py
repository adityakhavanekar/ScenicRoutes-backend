import json
import glob
from fastapi import FastAPI
from pydantic import BaseModel
from shapely.geometry import shape, LineString
from shapely.ops import nearest_points

app = FastAPI(title="ScenicRoutes Backend")

# Load ALL state geojson files at startup
BYWAYS = []
for filepath in glob.glob("*_scenic_byways.geojson"):
    with open(filepath) as f:
        data = json.load(f)
    for feature in data["features"]:
        geom = shape(feature["geometry"])
        props = feature["properties"]
        BYWAYS.append({
            "name": props.get("NAME", "Unnamed"),
            "state": props.get("STATE", "?"),
            "geometry": geom
        })

print(f"Loaded {len(BYWAYS)} byways from all state files")


class RouteRequest(BaseModel):
    source_lat: float
    source_lon: float
    dest_lat: float
    dest_lon: float


@app.get("/")
def health_check():
    return {"status": "ok", "message": "ScenicRoutes backend is running"}


@app.post("/scenic-waypoints")
def scenic_waypoints(req: RouteRequest):
    route_line = LineString([
        (req.source_lon, req.source_lat),
        (req.dest_lon, req.dest_lat)
    ])
    corridor = route_line.buffer(1.0)

    candidates = []
    seen_names = set()

    for byway in BYWAYS:
        if not corridor.intersects(byway["geometry"]):
            continue

        # Skip duplicate byway names (some are split into segments)
        if byway["name"] in seen_names:
            continue
        seen_names.add(byway["name"])

        # Find the point on this byway nearest to the route line
        pt_on_route, pt_on_byway = nearest_points(route_line, byway["geometry"])

        # Detour distance: how far the byway point is from the route (in degrees)
        detour = route_line.distance(byway["geometry"])

        candidates.append({
            "name": byway["name"],
            "state": byway["state"],
            "waypoint_lat": pt_on_byway.y,
            "waypoint_lon": pt_on_byway.x,
            "detour_degrees": round(detour, 4)
        })

    # Sort by smallest detour first (least out-of-the-way scenic options on top)
    candidates.sort(key=lambda c: c["detour_degrees"])

    return {
        "count": len(candidates),
        "waypoints": candidates
    }