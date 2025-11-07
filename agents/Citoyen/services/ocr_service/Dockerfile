FROM python:3.10-slim

# Install system dependencies
RUN apt-get update && \
    apt-get install -y poppler-utils tesseract-ocr libgl1 && \
    rm -rf /var/lib/apt/lists/*

# Set workdir
WORKDIR /app

# Copy files
COPY . .

# Install Python deps
RUN pip install --no-cache-dir -r requirements.txt

# Launch server
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
