"""Extract the 32 Dominican demarcations from Natural Earth (public domain) into a small file.

Only needed to rebuild data/provinces.geojson. Requires shapely. Source file:
https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_10m_admin_1_states_provinces.geojson

    python scripts/build_map.py ne_10m_admin_1_states_provinces.geojson
"""
import json
import sys
from pathlib import Path

from shapely import maximum_inscribed_circle
from shapely.geometry import mapping, shape

OUTPUT = Path(__file__).resolve().parents[1] / "data" / "provinces.geojson"
LABELS = {"Espaillat": (-70.40, 19.56)}      # moved by hand so it does not touch its neighbor
RENAME = {"La Estrelleta": "Elías Piña", "El Seybo": "El Seibo", "Hermanas": "Hermanas Mirabal"}


def rounded(value):
    return [rounded(v) for v in value] if isinstance(value, (list, tuple)) else round(value, 4)


features = []
for item in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))["features"]:
    if item["properties"].get("adm0_a3") != "DOM":
        continue
    geometry = shape(item["geometry"])
    largest = max(getattr(geometry, "geoms", [geometry]), key=lambda part: part.area)
    center = maximum_inscribed_circle(largest).coords[0]        # the roomiest spot for a label
    name = item["properties"]["name"]
    features.append({"type": "Feature", "geometry": {"type": geometry.geom_type, "coordinates": rounded(mapping(geometry)["coordinates"])},
                     "properties": {"name": RENAME.get(name, name), "label": rounded(LABELS.get(name, center))}})
features.sort(key=lambda f: f["properties"]["name"])
assert len(features) == 32
OUTPUT.write_text(json.dumps({"type": "FeatureCollection", "features": features}, ensure_ascii=False), encoding="utf-8")
print(f"{len(features)} demarcations -> {OUTPUT}")
