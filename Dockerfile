# Haber üretici (worker): Python + Playwright Chromium (Instagram görselleri için).
# Resmî Playwright imajı tarayıcıları ve sistem bağımlılıklarını hazır getirir.
FROM mcr.microsoft.com/playwright/python:v1.65.3-noble

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Europe/Istanbul \
    BRIEF_DATA_DIR=/data BRIEF_PUBLIC_DIR=/public

# Türkçe karakterleri düzgün gösteren fontlar (Inter + Noto Serif)
RUN apt-get update && apt-get install -y --no-install-recommends fonts-inter fonts-noto-core tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN python3 -m pip install --no-cache-dir --break-system-packages -r requirements.txt
COPY brief ./brief
COPY sources.toml .

CMD ["python3", "-m", "brief", "schedule"]
