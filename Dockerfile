FROM python:3.10-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    CHROME_BINARY=/usr/bin/chromium \
    CHROMEDRIVER_PATH=/usr/bin/chromedriver \
    DEFAULT_HEADLESS=1 \
    STREAMLIT_SERVER_HEADLESS=true

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        chromium \
        chromium-driver \
        fonts-liberation \
        libatk-bridge2.0-0 \
        libatk1.0-0 \
        libdrm-dev \
        libgbm1 \
        libnss3 \
        libxcomposite1 \
        libxcursor1 \
        libxdamage1 \
        libxkbcommon0 \
        libxrandr2 \
        libxss1 \
        libxtst6 \
        wget \
        ca-certificates \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY pyproject.toml poetry.lock* ./

RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir \
        selenium==4.38.0 \
        pandas==2.3.3 \
        openpyxl==3.1.5 \
        streamlit==1.40.0

COPY rpachallenge ./rpachallenge
COPY README.md .

EXPOSE 8501

CMD ["streamlit", "run", "rpachallenge/app.py", "--server.port=8501", "--server.address=0.0.0.0"]
