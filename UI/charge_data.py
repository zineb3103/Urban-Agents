import geopandas as gpd
import pandas as pd
import requests
from shapely.geometry import Polygon
from sqlalchemy import create_engine, text
import psycopg2
from psycopg2.extras import execute_values

# --- Connexion à la base PostGIS
DB_URL = "postgresql://postgres:postgres@localhost:5432/sig_db"
engine = create_engine(DB_URL)

# --- Définir le polygone d’intérêt
zone_coords = [(-1.89176, 34.643871), (-1.892722, 34.646786), (-1.893517, 34.649275),
               (-1.906663, 34.663944), (-1.874001, 34.667924), (-1.869171, 34.66559),
               (-1.866394, 34.661816), (-1.866526, 34.655538), (-1.865672, 34.649568),
               (-1.87244, 34.644805), (-1.875814, 34.648172), (-1.88565, 34.645632),
               (-1.89176, 34.643871)]
zone_poly = Polygon(zone_coords)
zone_gdf = gpd.GeoDataFrame(geometry=[zone_poly], crs="EPSG:4326")

# --- Liste des couches à traiter
layer_list = [
    "pa_a", "pa_b", "pa_c", "pa_d", "pa_e", "pa_bornes", "pa_cfp", "pa_cm", "pa_cp", "pa_cqp", "pa_cultuelle",
    "pa_ec", "pa_el", "pa_ep", "pa_es", "pa_ev", "pa_g",
    "pa_hp", "pa_in", "pa_limite_secteur", "pa_m", "pa_p", "pa_pl", "pa_pont", "pa_ppu", "pa_prk", "pa_pu",
    "pa_rp", "pa_rs", "pa_s", "pa_servitudes", "pa_sr", "pa_voie", "pa_za", "pa_zal", "pa_zb", "pa_zc", "pa_ze",
    "pa_zf", "pa_zge", "pa_zhr", "pa_zm", "pa_zna", "pa_zone_autre", "pa_zr", "pa_zs", "pa_zrs", "pa_zt", "pa_ztl", "pa_ztp"
]

# --- Fonction de chargement WFS et filtrage spatial
def load_zones_from_layer(layer_name):
    url = "http://81.192.142.94/geoserver/AUOSIG/wfs"
    params = {
        "service": "WFS",
        "version": "1.0.0",
        "request": "GetFeature",
        "typeName": f"AUOSIG:{layer_name}",
        "outputFormat": "application/json"
    }
    try:
        r = requests.get(url, params=params, timeout=10)
        r.raise_for_status()
        gdf = gpd.GeoDataFrame.from_features(r.json()["features"])
    except Exception as e:
        print(f"[!] Erreur WFS pour {layer_name} : {e}")
        return gpd.GeoDataFrame()

    if gdf.empty:
        return gdf

    if gdf.crs is None:
        gdf.set_crs("EPSG:26191", inplace=True)
    gdf = gdf.to_crs("EPSG:4326")
    gdf["layer"] = layer_name
    return gdf[gdf.geometry.intersects(zone_poly)]

# --- Chargement et filtrage des données
all_filtered = []
for layer in layer_list:
    print(f"🔎 Traitement couche : {layer}")
    filtered = load_zones_from_layer(layer)
    if not filtered.empty:
        print(f"✅ {layer} → {len(filtered)} zones intersectées")
        all_filtered.append(filtered)
    else:
        print(f"🚫 {layer} → 0 zone intersectée (ignorée)")

def force_to_polygon(geom):
    if geom.geom_type == "Polygon":
        return geom
    elif geom.geom_type == "MultiPolygon":
        # On prend le plus grand polygone contenu
        largest = max(geom.geoms, key=lambda g: g.area)
        return largest
    else:
        return None

# Appliquer la conversion
# --- Préparation et insertion en base
if all_filtered:
    # Fusionner toutes les zones dans un GeoDataFrame
    all_zones = gpd.GeoDataFrame(pd.concat(all_filtered, ignore_index=True), crs="EPSG:4326")

    # Ajouter colonnes complémentaires
    all_zones["zone_name"] = all_zones["layer"].apply(lambda x: f"Zone filtrée {x}")
    all_zones["pdf_path"] = "/pdfs/auto_generated.pdf"

    all_zones["geometry"] = all_zones.geometry.apply(force_to_polygon)
    all_zones = all_zones[all_zones["geometry"].notnull()]
    all_zones = all_zones[all_zones.geometry.geom_type == "Polygon"]

    # Convertir vers WKB
    records = [
        (row["zone_name"], row["pdf_path"], row["geometry"].wkb)
        for _, row in all_zones.iterrows()
    ]

    if not records:
        print("❌ Aucune géométrie exploitable de type Polygon.")
    else:
        # Création de la table si elle n’existe pas
        with engine.begin() as conn:
            conn.execute(text("""
                CREATE TABLE IF NOT EXISTS zones_filtrees (
                    id SERIAL PRIMARY KEY,
                    zone_name TEXT NOT NULL,
                    pdf_path TEXT,
                    geom geometry(Polygon, 4326)
                );
            """))

        # Insertion par psycopg2
        try:
            with psycopg2.connect(
                dbname="sig_db", user="postgres", password="postgres", host="localhost", port=5432
            ) as conn:
                with conn.cursor() as cur:
                    insert_query = """
                        INSERT INTO zones_filtrees (zone_name, pdf_path, geom)
                        VALUES %s
                    """
                    execute_values(
                        cur,
                        insert_query,
                        records,
                        template="(%s, %s, ST_SetSRID(%s::geometry, 4326))"
                    )
            print(f"✅ {len(records)} zones enregistrées dans `zones_filtrees`.")
        except Exception as e:
            print(f"❌ Erreur psycopg2 : {e}")
else:
    print("⚠️ Aucune couche avec des zones intersectées. Rien à insérer.")
