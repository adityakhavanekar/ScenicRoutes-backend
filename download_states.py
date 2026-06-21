import requests
import json
import time

SERVICE = "https://geo.dot.gov/server/rest/services/US_Scenic_Byways/MapServer"

# 1. Get the list of all layers
resp = requests.get(f"{SERVICE}?f=json")
layers = resp.json()["layers"]

# 2. Find the per-state data layers (named like "XX_ScenicByways")
#    These are the leaf layers with actual geometry.
state_layers = [
    layer for layer in layers
    if layer["name"].endswith("_ScenicByways")
]

print(f"Found {len(state_layers)} state byway layers")

# 3. Download each as GeoJSON
for layer in state_layers:
    layer_id = layer["id"]
    name = layer["name"]              # e.g. "NY_ScenicByways"
    state = name.split("_")[0].lower()  # e.g. "ny"

    url = f"{SERVICE}/{layer_id}/query?where=1=1&outFields=*&f=geojson"
    try:
        r = requests.get(url, timeout=60)
        data = r.json()
        feature_count = len(data.get("features", []))
        if feature_count == 0:
            print(f"  {name}: empty, skipping")
            continue
        filename = f"{state}_scenic_byways.geojson"
        with open(filename, "w") as f:
            json.dump(data, f)
        print(f"  {name}: saved {feature_count} byways -> {filename}")
    except Exception as e:
        print(f"  {name}: failed ({e})")
    time.sleep(0.3)  # be polite to the server

print("Done")