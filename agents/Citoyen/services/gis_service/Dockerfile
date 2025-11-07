FROM python:3.10-slim

# Dépendances système pour psycopg2 et géopandas
RUN apt-get update && apt-get install -y \
    build-essential \
    gdal-bin \
    libgdal-dev \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Définir le répertoire de travail
WORKDIR /app

# Copier les fichiers nécessaires
COPY . .

# Installer les dépendances Python
RUN pip install --no-cache-dir -r requirements.txt

# Port exposé
EXPOSE 8001

# Lancer l’API
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
