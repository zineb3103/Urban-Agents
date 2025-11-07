import streamlit as st
import folium
from streamlit_folium import st_folium
import geopandas as gpd
import pandas as pd
from shapely.geometry import Polygon
from sqlalchemy import create_engine

st.set_page_config(page_title="Zones filtrées AUOSIG", layout="wide")
st.title("🧭 Zones AUOSIG (depuis PostGIS)")
st.markdown("Affichage des zones filtrées à partir de la base de données")

# --- 📦 Polygone manuel (zone d'intérêt)
zone_coords = [(-1.89176, 34.643871), (-1.892722, 34.646786), (-1.893517, 34.649275),
               (-1.906663, 34.663944), (-1.874001, 34.667924), (-1.869171, 34.66559),
               (-1.866394, 34.661816), (-1.866526, 34.655538), (-1.865672, 34.649568),
               (-1.87244, 34.644805), (-1.875814, 34.648172), (-1.88565, 34.645632),
               (-1.89176, 34.643871)]
zone_poly = Polygon(zone_coords)
zone_gdf = gpd.GeoDataFrame(geometry=[zone_poly], crs="EPSG:4326")

# --- 🎨 Couleurs par couche (dérivées depuis le nom "Zone filtrée pa_*")
layer_colors = {
    "pa_a": "#1f77b4", "pa_b": "#ff7f0e", "pa_c": "#2ca02c", "pa_d": "#d62728", "pa_e": "#9467bd",
    "pa_bornes": "#8c564b", "pa_cfp": "#e377c2", "pa_cm": "#7f7f7f", "pa_cp": "#bcbd22",
   "pa_cqp": "#17becf", "pa_cultuelle": "#aec7e8", "pa_ec": "#ffbb78", "pa_el": "#98df8a",
    "pa_ep": "#ff9896", "pa_es": "#c5b0d5", "pa_ev": "#c49c94", "pa_g": "#f7b6d2",
    "pa_hp": "#e41a1c", "pa_in": "#377eb8", "pa_limite_secteur": "#4daf4a", "pa_m": "#984ea3",
   "pa_p": "#ff7f00", "pa_pl": "#ffff33", "pa_pont": "#a65628", "pa_ppu": "#f781bf",
   "pa_prk": "#999999", "pa_rp": "#fc8d62", "pa_rs": "#8da0cb",
    "pa_s": "#e78ac3", "pa_servitudes": "#a6d854", "pa_sr": "#ffd92f", "pa_voie": "#e5c494",
   "pa_za": "#b3b3b3", "pa_zal": "#1b9e77", "pa_zb": "#d95f02", "pa_zc": "#7570b3",
    "pa_ze": "#e7298a", "pa_zf": "#66a61e", "pa_zge": "#e6ab02", "pa_zhr": "#a6761d",
    "pa_zm": "#666666", "pa_zna": "#b2df8a", "pa_zone_autre": "#fb9a99", "pa_zr": "#cab2d6",
    "pa_zs": "#ffff99", "pa_zrs": "#fdbf6f", "pa_zt": "#b15928", "pa_ztl": "#1f78b4", "pa_ztp": "#33a02c"
}

# --- Connexion à la base PostGIS
DB_URL = "postgresql://postgres:postgres@localhost:5432/sig_db"
engine = create_engine(DB_URL)

# --- Charger les zones depuis la base
query = "SELECT id, zone_name, pdf_path, geom FROM zones_filtrees;"
zones_db = gpd.read_postgis(query, engine, geom_col="geom")

# --- Filtrer par intersection avec le polygone d’intérêt
filtered_zones = zones_db[zones_db.intersects(zone_poly)].copy()
filtered_zones = filtered_zones.set_crs("EPSG:4326")

# --- 🌍 Carte Folium
m = folium.Map(location=[34.685, -1.91], zoom_start=15)

# 🗺️ Fond de carte WMS
folium.raster_layers.WmsTileLayer(
    url="http://81.192.142.94/geoserver/AUOSIG/wms",
    name="Plan d'Aménagement Oujda",
    layers="AUOSIG:pa_oujda",
    fmt="image/png",
    transparent=True,
    version="1.1.0",
    attr="GeoServer - AUOSIG"
).add_to(m)

# 🟥 Polygone de sélection
folium.GeoJson(
    zone_poly,
    name="Zone sélectionnée",
    style_function=lambda f: {"fillColor": "red", "color": "red", "weight": 2, "fillOpacity": 0.2}
).add_to(m)

# 🟦 Ajouter les zones filtrées depuis la base
for _, row in filtered_zones.iterrows():
    layer_name = row["zone_name"].lower().replace("zone filtrée ", "")
    color = layer_colors.get(layer_name, "#3388ff")
    folium.GeoJson(
        row["geom"],  # 🔁 correction ici
        tooltip=row["zone_name"],
        name=row["zone_name"],
        style_function=lambda f, c=color: {
            "fillColor": c,
            "color": c,
            "weight": 2,
            "fillOpacity": 0.5
        }
    ).add_to(m)


folium.LayerControl().add_to(m)
st_folium(m, width=1000, height=600)
