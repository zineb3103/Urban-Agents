import streamlit as st
st.set_page_config(
    page_title="Agent Citoyen", 
    layout="wide",
    page_icon="🧭",
    initial_sidebar_state="expanded"
)
import folium
from shapely.geometry import Polygon
from streamlit_folium import st_folium
import geopandas as gpd
import json
import requests
from paddleocr import PaddleOCR
import pandas as pd
import shapely.wkt
from pathlib import Path

OCR_API_URL = "http://ocr_service:8000/extract" #pour docker
#OCR_API_URL = "http://localhost:8000/extract"
#GIS_API_URL = "http://localhost:8001/intersect"  
GIS_API_URL ="http://gis_service:8001/intersect" #dans Docker
def call_ocr_api(file):
    try:
        files = {"file": (file.name, file, file.type)}
        response = requests.post(OCR_API_URL, files=files)
        if response.status_code == 200 and "coordinates" in response.json():
            return response.json()["coordinates"]
        else:
            st.error(f"Erreur OCR API : {response.text}")
            return []
    except Exception as e:
        st.error(f"Exception pendant appel OCR : {e}")
        return []
# Custom CSS for modern styling
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 15px;
        margin-bottom: 2rem;
        text-align: center;
        color: white;
    }
    
    .card {
        background: white;
        padding: 1.5rem;
        border-radius: 10px;
        box-shadow: 0 4px 6px rgba(0, 0, 0, 0.1);
        margin: 1rem 0;
        border-left: 4px solid #667eea;
    }
    
    .metric-card {
        background: linear-gradient(135deg, #f5f7fa 0%, #c3cfe2 100%);
        padding: 1rem;
        border-radius: 10px;
        text-align: center;
        margin: 0.5rem 0;
    }
    
    .success-alert {
        background: #d4edda;
        color: #155724;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        margin: 1rem 0;
    }
    
    .warning-alert {
        background: #fff3cd;
        color: #856404;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #ffc107;
        margin: 1rem 0;
    }
    
    .info-alert {
        background: #d1ecf1;
        color: #0c5460;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #17a2b8;
        margin: 1rem 0;
    }
    
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 0.5rem 1rem;
        font-weight: 500;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 4px 8px rgba(0, 0, 0, 0.2);
    }
    
    .coordinate-input {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
        border: 1px solid #e9ecef;
    }
</style>
""", unsafe_allow_html=True)

# Header
st.markdown("""
<div class="main-header">
    <h1>🧭 Agent Citoyen</h1>
    <p>Définissez votre terrain et découvrez les zones d'intersection</p>
</div>
""", unsafe_allow_html=True)

# Initialize session state
default_values = {
    "show_map": False,
    "map_coords": [],
    "detected_zone": None,
    "num_corners": 4,
    "extracted_coords": None,
    "manual_coords_updated": False,
    "map_refresh_counter": 0
}

for key, default in default_values.items():
    if key not in st.session_state:
        st.session_state[key] = default

# --- HELPER FUNCTIONS ---
def validate_coordinates(lat, lon):
    """Validate latitude and longitude ranges"""
    return -90 <= lat <= 90 and -180 <= lon <= 180

def coordinates_are_valid(coords):
    """Check if coordinates list is valid"""
    if coords is None or len(coords) < 3:
        return False
    return all(validate_coordinates(lat, lon) and not (lat == 0.0 and lon == 0.0) for lat, lon in coords)

def display_metric_card(title, value, subtitle=""):
    """Display a metric card"""
    st.markdown(f"""
    <div class="metric-card">
        <h3 style="margin: 0; color: #333;">{title}</h3>
        <h2 style="margin: 0; color: #667eea;">{value}</h2>
        <p style="margin: 0; color: #666; font-size: 0.9rem;">{subtitle}</p>
    </div>
    """, unsafe_allow_html=True)

def display_alert(message, alert_type="info"):
    """Display styled alert"""
    st.markdown(f"""
    <div class="{alert_type}-alert">
        {message}
    </div>
    """, unsafe_allow_html=True)

# --- MAIN INTERFACE ---

# Step 1: File Upload (First Priority)
st.markdown("## 📁 Étape 1: Importer un fichier (Optionnel)")
st.markdown("Commencez par importer un fichier contenant des coordonnées, ou saisissez-les manuellement.")

uploaded_file = st.file_uploader(
    "Sélectionnez un fichier de coordonnées",
    type=["csv", "xlsx", "pdf", "jpg", "png", "jpeg"],
    help="Formats supportés: CSV, Excel, PDF, Images (JPG, PNG)"
)

# Process uploaded file
file_coords = None
if uploaded_file:
    if st.session_state.extracted_coords is None:
        with st.spinner("🔍 Extraction des coordonnées en cours..."):
            try:
                file_coords = call_ocr_api(uploaded_file)
                st.session_state.extracted_coords = file_coords
                if file_coords:
                    st.session_state.num_corners = len(file_coords)
                    st.session_state.manual_coords_updated = True
                    display_alert(f"✅ {len(file_coords)} coordonnées extraites avec succès!", "success")
                else:
                    display_alert("⚠️ Aucune coordonnée trouvée dans le fichier", "warning")
            except Exception as e:
                display_alert(f"❌ Erreur lors de l'extraction: {str(e)}", "warning")
                st.session_state.extracted_coords = []
    else:
        file_coords = st.session_state.extracted_coords

# Reset button for file
if st.session_state.extracted_coords is not None:
    if st.button("🔄 Réinitialiser le fichier importé"):
        st.session_state.extracted_coords = None
        st.session_state.manual_coords_updated = False
        st.rerun()

st.markdown("---")

# Step 2: Manual Coordinate Input
st.markdown("## ✏️ Étape 2: Coordonnées du terrain")

# Coordinate input fields
st.markdown("### 📍 Coordonnées des coins")
manual_coords = []

# Pre-fill with extracted coordinates if available
prefill_coords = []
if st.session_state.extracted_coords and st.session_state.manual_coords_updated:
    prefill_coords = st.session_state.extracted_coords[:st.session_state.num_corners]
    # Pad with zeros if needed
    while len(prefill_coords) < st.session_state.num_corners:
        prefill_coords.append((0.0, 0.0))

for i in range(1, st.session_state.num_corners + 1):
    with st.container():
        st.markdown(f"**Coin {i}**")
        col1, col2 = st.columns(2)
        
        # Pre-fill values if available
        default_lat = prefill_coords[i-1][0] if i-1 < len(prefill_coords) else 0.0
        default_lon = prefill_coords[i-1][1] if i-1 < len(prefill_coords) else 0.0
        
        lat = col1.number_input(
            f"Latitude",
            key=f"lat_{i}",
            format="%.6f",
            min_value=-90.0,
            max_value=90.0,
            value=default_lat,
            help="Coordonnée nord-sud (-90° à 90°)"
        )
        lon = col2.number_input(
            f"Longitude",
            key=f"lon_{i}",
            format="%.6f",
            min_value=-180.0,
            max_value=180.0,
            value=default_lon,
            help="Coordonnée est-ouest (-180° à 180°)"
        )
        manual_coords.append((lat, lon))

# Corner management (minimal, below coordinate inputs)
col1, col2, col3 = st.columns([1, 1, 2])

with col1:
    if st.button("➕", help="Ajouter un coin"):
        if st.session_state.num_corners < 10:
            st.session_state.num_corners += 1
            st.rerun()
        else:
            display_alert("⚠️ Maximum 10 coins autorisés", "warning")

with col2:
    if st.button("➖", help="Supprimer un coin"):
        if st.session_state.num_corners > 3:
            st.session_state.num_corners -= 1
            st.rerun()
        else:
            display_alert("⚠️ Minimum 3 coins requis", "warning")

with col3:
    st.write(f"**{st.session_state.num_corners} coins**")

# Determine which coordinates to use
coords = manual_coords  # Always use manual coords (which might be pre-filled)

# Validation and polygon creation
valid_coords = False
polygon = None

if coordinates_are_valid(coords):
    try:
        polygon_coords = coords + [coords[0]]
        polygon_coords_lonlat = [(lon, lat) for lat, lon in polygon_coords]
        polygon = Polygon(polygon_coords_lonlat)
        
        if polygon.is_valid:
            # Calculate area
            area_m2 = polygon.area * (111320 ** 2)
            center_lat = sum(lat for lat, lon in coords) / len(coords)
            center_lon = sum(lon for lat, lon in coords) / len(coords)
            valid_coords = True
            
            # Display polygon info
            col1, col2, col3 = st.columns(3)
            with col1:
                display_metric_card("Surface", f"{area_m2:.2f} m²", "Surface approximative")
            with col2:
                display_metric_card("Coins", f"{len(coords)}", "Nombre de points")
            with col3:
                display_metric_card("Centre", f"{center_lat:.4f}, {center_lon:.4f}", "Lat, Lon")
                
        else:
            display_alert("⚠️ Le polygone formé n'est pas valide (lignes qui se croisent)", "warning")
    except Exception as e:
        display_alert(f"❌ Erreur lors de la création du polygone: {str(e)}", "warning")

st.markdown("---")

# Step 3: Map Display and Results
st.markdown("## 🗺️ Étape 3: Visualisation et résultats")

if valid_coords:
    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("📍 Afficher la carte et analyser", type="primary"):
            with st.spinner("🔍 Recherche des zones d'intersection..."):
                try:
                    coords_latlon=[(pt[1],pt[0]) for pt in polygon.exterior.coords[:-1]]
                    response=requests.post(GIS_API_URL,json={"coordinates":coords_latlon})
                    response.raise_for_status()
                    data=response.json()
                    zones=data.get("zones",[])
                    if zones:
                        zone_df=pd.DataFrame(zones)
                        zone_df["geometry"]=zone_df["geometry"].apply(shapely.wkt.loads)
                        zone_gdf=gpd.GeoDataFrame(zone_df,geometry="geometry",crs="EPSG:4326")
                        st.session_state.detected_zone=zone_gdf
                        st.session_state.show_map=True
                        st.session_state.map_coords=coords.copy()
                        st.session_state.map_refresh_counter+=1
                    else:
                        display_alert("ℹ️ Aucune zone d'intersection détectée pour ce terrain.", "info")
                except Exception as e:
                    display_alert(f"❌ Erreur lors de la recherche des zones d'intersection: {str(e)}", "warning")

    with col2:
        if st.button("🎯 Recentrer sur le terrain"):
            if st.session_state.show_map:
                st.session_state.map_coords = coords.copy()
                st.session_state.map_refresh_counter += 1  # Force map refresh
                st.rerun()
            else:
                display_alert("⚠️ Veuillez d'abord afficher la carte", "warning")

    with col3:
        if st.button("🗑️ Masquer la carte"):
            st.session_state.show_map = False
            st.session_state.detected_zone = None
            st.session_state.map_coords = []

# Display map and results
if st.session_state.show_map and st.session_state.map_coords:
    coords_to_display = st.session_state.map_coords
    polygon_coords = coords_to_display + [coords_to_display[0]]
    polygon_coords_for_map = [[lat, lon] for lat, lon in polygon_coords]

    center_lat = sum(lat for lat, lon in coords_to_display) / len(coords_to_display)
    center_lon = sum(lon for lat, lon in coords_to_display) / len(coords_to_display)

    try:
        # Create map
        m = folium.Map(location=[center_lat, center_lon], zoom_start=17)

        # Add detected zones
        if st.session_state.detected_zone is not None and not st.session_state.detected_zone.empty:
            for idx, row in st.session_state.detected_zone.iterrows():
                folium.GeoJson(
                    row.geometry.__geo_interface__,
                    tooltip=f"Zone: {row['zone_name']}",
                    style_function=lambda f: {
                        "fillColor": "#FFA500",
                        "color": "#FF6B35",
                        "weight": 2,
                        "fillOpacity": 0.4,
                    },
                ).add_to(m)

        # Add user polygon
        folium.Polygon(
            locations=polygon_coords_for_map,
            color="#667eea",
            weight=3,
            fill=True,
            fill_color="blue",
            fill_opacity=0.7,
            popup="Terrain défini",
        ).add_to(m)


        folium.LayerControl().add_to(m)

        # Display map
        st.markdown("### 🌍 Carte interactive")
        st_folium(m, width=1500, height=600, key=f"map_{st.session_state.map_refresh_counter}")
        st.markdown("### 🛰️ Carte réglementaire (GeoServer)")
        m2 = folium.Map(location=[center_lat, center_lon], zoom_start=17)
        folium.raster_layers.WmsTileLayer(
            url="http://81.192.142.94/geoserver/AUOSIG/wms",
            name="Plan d'Aménagement Oujda",
            layers="AUOSIG:pa_oujda",
            fmt="image/png",
            transparent=True,
            version="1.1.0",
            attr="GeoServer - AUOSIG"
        ).add_to(m2)
                # Add detected zones
        if st.session_state.detected_zone is not None and not st.session_state.detected_zone.empty:
            for idx, row in st.session_state.detected_zone.iterrows():
                folium.GeoJson(
                    row.geometry.__geo_interface__,
                    tooltip=f"Zone: {row['zone_name']}",
                    style_function=lambda f: {
                        "fillColor": "#FFA500",
                        "color": "#FF6B35",
                        "weight": 2,
                        "fillOpacity": 0.4,
                    },
                ).add_to(m2)
        folium.Polygon(
            locations=polygon_coords_for_map,
            color="#667eea",
            weight=3,
            fill=True,
            fill_color="blue",
            fill_opacity=0.7,
            popup="Terrain défini",
        ).add_to(m2)

        folium.LayerControl().add_to(m2)
        st_folium(m2, width=1500, height=600, key=f"map_{st.session_state.map_refresh_counter}")

        # Display results
        if st.session_state.detected_zone is not None and not st.session_state.detected_zone.empty:
            st.markdown("### 📊 Zones d'intersection détectées")
            
            # Summary metrics
            num_zones = len(st.session_state.detected_zone)
            col1, col2 = st.columns(2)
            with col1:
                display_metric_card("Zones trouvées", num_zones, "Zones en intersection")
            with col2:
                display_metric_card("Statut", "✅ Intersection détectée", "Analyse terminée")
            
            # Zone details
            st.markdown("### 📄 Détails des zones")
            for idx, row in st.session_state.detected_zone.iterrows():
                with st.expander(f"🔹 {row['zone_name']}", expanded=True):
                    col1, col2 = st.columns([3, 1])
                    with col1:
                        st.write(f"**Zone:** {row['zone_name']}")
                        st.write(f"**Chemin PDF:** {row['pdf_path']}")
                    with col2:
                        try:
                            pdf_filename = Path(row['pdf_path']).name  # ex: "xyz.pdf"
                            pdf_local_path = Path("public/pdfs") / pdf_filename
                            with open(pdf_local_path, "rb") as file:
                                st.download_button(
                                    label="📥 Télécharger PDF",
                                    data=file,
                                    file_name=pdf_filename,
                                    mime="application/pdf",
                                    key=f"download_{idx}",
                                )
                        except Exception as e:
                            st.error(f"❌ PDF introuvable : {e}")
            
            # Data table
            if st.checkbox("🔍 Voir les données détaillées"):
                df_display = st.session_state.detected_zone.drop(columns=['geometry']).copy()
                st.dataframe(df_display, use_container_width=True)
        else:
            display_alert("ℹ️ Aucune zone d'intersection détectée pour ce terrain.", "info")

        # Coordinate summary
        with st.expander("📋 Résumé des coordonnées", expanded=False):
            coord_df = pd.DataFrame(
                [(i, lat, lon) for i, (lat, lon) in enumerate(coords_to_display, 1)],
                columns=["Coin", "Latitude", "Longitude"]
            )
            st.dataframe(coord_df, use_container_width=True)

    except Exception as e:
        display_alert(f"❌ Erreur lors de l'affichage de la carte: {str(e)}", "warning")

else:
    display_alert("📝 Veuillez saisir des coordonnées valides et cliquer sur 'Afficher la carte'", "info")

# Sidebar with help
with st.sidebar:
    st.markdown("## 📚 Guide d'utilisation")
    
    st.markdown("### 1️⃣ Importer un fichier")
    st.markdown("""
    - **CSV/Excel**: Colonnes 'latitude'/'longitude' ou 'lat'/'lon'
    - **PDF**: Extraction automatique des coordonnées
    - **Images**: Reconnaissance OCR des coordonnées
    """)
    
    st.markdown("### 2️⃣ Modifier les coordonnées")
    st.markdown("""
    - Les coordonnées extraites apparaissent automatiquement
    - Modifiez-les si nécessaire
    - Utilisez ➕/➖ pour ajuster le nombre de coins
    """)
    
    st.markdown("### 3️⃣ Visualiser")
    st.markdown("""
    - Cliquez sur 'Afficher la carte'
    - Visualisez votre terrain et les zones d'intersection
    - Téléchargez les PDFs des zones concernées
    """)
    
    st.markdown("### 📏 Formats de coordonnées")
    st.markdown("""
    - **Latitude**: -90° à 90° (Nord-Sud)
    - **Longitude**: -180° à 180° (Est-Ouest)
    - **Format**: Degrés décimaux (ex: 34.123456)
    """)
    
    st.markdown("### 🎯 Conseils")
    st.markdown("""
    - Entrez les coins dans l'ordre (horaire/anti-horaire)
    - Minimum 3 coins pour un polygone valide
    - Vérifiez que les lignes ne se croisent pas
    """)

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 2rem;">
    <p>🧭 Agent Citoyen - Analyse géospatiale de terrains</p>
    <p>Développé avec ❤️ using Streamlit</p>
</div>
""", unsafe_allow_html=True)
