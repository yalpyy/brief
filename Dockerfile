# Haber üretici (worker): Python + Playwright Chromium (Instagram görselleri için)
FROM python:3.12-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Europe/Istanbul \
    BRIEF_DATA_DIR=/data BRIEF_PUBLIC_DIR=/public \
    PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

# Türkçe karakterleri düzgün gösteren fontlar (Inter + Noto Serif)
RUN apt-get update && apt-get install -y --no-install-recommends fonts-inter fonts-noto-core tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
    && python -m playwright install --with-deps chromium \
    && rm -rf /var/lib/apt/lists/*
COPY brief ./brief
COPY sources.toml .

CMD ["python", "-m", "brief", "schedule"]
