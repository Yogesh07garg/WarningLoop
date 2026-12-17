"""Private local inspection of a fixed public-data tile. Never used by routing."""

import hashlib
import os
from functools import lru_cache
from pathlib import Path

import rasterio
from rasterio.features import shapes
from rasterio.windows import from_bounds

SOURCE = Path(
    os.getenv(
        "WARNINGLOOP_RASTER",
        "feasibility-lab/experiments/batch-04-geospatial-offline/assets/ID184_N30_E70_RP100_depth_reclass.tif",
    )
)
SHA = "f80034577aaccb42e2339f98681b7bcb86f8ee94428eaec3811f31e800cd8eab"


@lru_cache(maxsize=1)
def overlay():
    raw = SOURCE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != SHA:
        raise ValueError("Unknown layer")
    with rasterio.io.MemoryFile(raw) as mem, mem.open() as src:
        if src.crs.to_epsg() != 4326 or src.nodata != 255:
            raise ValueError("Unexpected metadata")
        window = (
            from_bounds(77.175, 28.60, 77.265, 28.665, src.transform)
            .round_offsets()
            .round_lengths()
        )
        cells = src.read(1, window=window)
        features = [
            {"type": "Feature", "properties": {"code": int(value)}, "geometry": geom}
            for geom, value in shapes(
                cells, mask=cells != 255, transform=src.window_transform(window)
            )
        ]
        return {
            "type": "FeatureCollection",
            "features": features,
            "nodata": int((cells == 255).sum()),
            "resolution": src.res,
            "digest": SHA,
        }


if __name__ == "__main__":
    layer = overlay()
    print(
        "RP100 Delhi window",
        len(layer["features"]),
        "polygons",
        layer["nodata"],
        "nodata cells",
        sorted({f["properties"]["code"] for f in layer["features"]}),
    )
