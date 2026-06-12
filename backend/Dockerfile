FROM python:3.11-slim

WORKDIR /app

# System deps (untuk unstructured/pdf processing & healthcheck)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    libmagic1 \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Pre-create dirs (akan di-mount sbg volume juga)
RUN mkdir -p /app/data/dummy_docs /app/chroma_db

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
