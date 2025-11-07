from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from shapely.geometry import Polygon
from zone_intersection import ZoneIntersection
from pydantic import BaseModel
from typing import List

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
db_url = "postgresql://postgres:postgres@postgis_Agent:5432/sig_db"
intersector = ZoneIntersection(db_url)

class PolygonInput(BaseModel):
    coordinates: List[List[float]]  # [[lat, lon], [lat, lon], ...]

@app.post("/intersect")
def intersect(input_data: PolygonInput):
    coords=input_data.coordinates
    if len(coords) < 3:
        raise HTTPException(status_code=400, detail="Minimum 3 points requis pour un polygone.")
    try:
        coords_closed = coords + [coords[0]]
        coords_lonlat=[(lon,lat) for lat,lon in coords_closed]
        polygon = Polygon(coords_lonlat)
        zone_gdf = intersector.get_intersections(polygon)
        if zone_gdf.empty:
            return {"message": "Aucune zone d'intersection trouvée."}
        results = []
        for index, row in zone_gdf.iterrows():
            results.append({
                "zone_name": row["zone_name"],
                "pdf_path": row["pdf_path"],
                "geometry": row["geometry"].wkt
            })
        return {"zones": results}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
