import os
from fpdf import FPDF

# Répertoire de destination
pdf_dir = "./pdfs"
os.makedirs(pdf_dir, exist_ok=True)

# Données des zones
zones = {
    "centre_ville.pdf": {
        "zone_name": "Zone : Centre-ville Oujda",
        "reglement": """
Règlement d'urbanisme - Centre-ville Oujda

- Type de constructions autorisées : R+3 maximum (commerces en RDC, habitations aux étages)
- Densité maximale : 80%
- Recul obligatoire : 3 mètres à l'avant, 1,5 mètre sur les côtés
- Stationnement : 1 place pour 100 m² construits
- Couleurs de façade recommandées : beige, ocre, blanc cassé
- Interdictions : Entrepôts industriels, constructions provisoires en tôle
"""
    },
    "hay_al_amal.pdf": {
        "zone_name": "Zone : Quartier Hay Al Amal",
        "reglement": """
Règlement d'urbanisme - Quartier Hay Al Amal

- Type de constructions autorisées : R+2 à usage résidentiel
- Surface minimale du terrain : 120 m²
- COS (Coefficient d'occupation du sol) : 0.6
- Hauteur maximale : 10 mètres
- Toitures : Obligatoirement en pente douce ou terrasse
- Obligation de plantation : 10% de la surface du terrain en espaces verts
"""
    },
    "universite_omp.pdf": {
        "zone_name": "Zone : Université Mohammed Premier",
        "reglement": """
Règlement d'urbanisme - Université Mohammed Premier

- Type de constructions autorisées : Établissements d’enseignement, bibliothèques, logements universitaires
- Hauteur maximale : R+4
- Emprise au sol maximale : 60%
- Distance minimale entre bâtiments : 6 mètres
- Interdictions : Commerces, industries, lieux de culte hors plan approuvé
- Accessibilité : Normes PMR obligatoires
"""
    },
    "technopole.pdf": {
        "zone_name": "Zone : Technopole Oujda",
        "reglement": """
Règlement d'urbanisme - Technopole Oujda

- Type de constructions autorisées : Bureaux, incubateurs, centres de recherche, espaces coworking
- R+2 autorisé : Oui, avec attiques en option
- Stationnement obligatoire : 1 place pour 50 m² de bureaux
- Hauteur libre : Jusqu'à 15 mètres
- Espaces verts : 15% minimum de la parcelle
- Signalétique : Uniformisation des enseignes (charte graphique)
"""
    },
    "gare_oujda.pdf": {
        "zone_name": "Zone : Gare Ferroviaire",
        "reglement": """
Règlement d'urbanisme - Zone Gare Ferroviaire

- Type de constructions autorisées : Commerces, cafés, bureaux, parkings, hôtels
- Emprise au sol maximale : 90%
- Réglementations spécifiques : Accès piéton prioritaire, zones de livraison restreintes
- Connexion transport : Obligatoire avec les voies de bus et taxis
- Nuisances : Traitement acoustique obligatoire
- Signalisation : Conforme aux normes ONCF
"""
    }
}

# ...
for filename, info in zones.items():
    pdf = FPDF()
    pdf.add_page()

    # Titre
    pdf.set_font("Arial", 'B', 14)
    titre = info["zone_name"].replace("’", "'").replace("–", "-")
    pdf.cell(200, 10, txt=titre, ln=True, align="C")

    # Contenu (nettoyé des caractères non-latin1)
    pdf.ln(10)
    pdf.set_font("Arial", size=12)
    texte = info["reglement"].replace("’", "'").replace("–", "-").replace("…", "...")
    pdf.multi_cell(0, 10, txt=texte)

    # Sauvegarde
    pdf.output(os.path.join(pdf_dir, filename))

print("✅ PDFs générés dans ./pdfs/")
