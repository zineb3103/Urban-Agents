import psycopg2
import pandas as pd
import geopandas as gpd
from shapely.geometry import Polygon
from shapely import wkt
from sqlalchemy import create_engine


class ZoneIntersection:

    def __init__(self, db_url: str):
        self.engine = create_engine(db_url)

    def get_intersections(self, polygon: Polygon)-> gpd.GeoDataFrame:
        try:
            polygon_wkt = polygon.wkt
            query = """
                SELECT zone_name, pdf_path, ST_AsText(geom) as geometry
                FROM zones_filtrees
                WHERE ST_Intersects(
                    geom,
                    ST_GeomFromText(%s, 4326)
                );
            """
            df = pd.read_sql(query, self.engine, params=(polygon_wkt,))
            if df.empty:
                return gpd.GeoDataFrame()

            df['geometry'] = df['geometry'].apply(wkt.loads)
            gdf = gpd.GeoDataFrame(df, geometry='geometry', crs="EPSG:4326")
            return gdf
        except Exception as e:
            print(f"Erreur de connexion ou d'interrogation : {e}")
            return gpd.GeoDataFrame()