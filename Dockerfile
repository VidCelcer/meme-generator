# Uradna osnovna slika Python
FROM python:3.12-slim

# Okoljske spremenljivke
ENV PORT=5000 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    RUNNING_IN_DOCKER=1

# Delovni direktorij v kontejnerju
WORKDIR /app

# Sistemska odvisnost: pisava za tekst na memih
RUN apt-get update \
    && apt-get install -y --no-install-recommends fonts-dejavu-core \
    && rm -rf /var/lib/apt/lists/*

# Python odvisnosti (najprej requirements.txt zaradi predpomnjenja slojev)
COPY requirements.txt .
RUN pip install -r requirements.txt

# Kopiranje izvorne kode v kontejner
COPY . .

# Port, na katerem posluša Flask
EXPOSE 5000

# Zagon aplikacije
CMD ["python", "app.py"]
