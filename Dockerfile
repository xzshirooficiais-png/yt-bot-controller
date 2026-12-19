FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install base dependencies and python packages
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Install Playwright browser and system OS dependencies
RUN playwright install-deps chromium && \
    playwright install chromium

# Copy app files
COPY . .

# Expose Render web port
EXPOSE 5000

# Run with Gunicorn (1 worker, multithreaded to handle health checks during tasks)
CMD ["gunicorn", "-b", "0.0.0.0:5000", "--workers=1", "--threads=4", "--timeout=120", "app:app"]
