FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# Install dependencies before copying the application for better build caching.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Run the application as an unprivileged user.
RUN groupadd --system app && useradd --system --gid app --home-dir /app app

COPY --chown=app:app . .

USER app

EXPOSE 8000

# Database migrations are run by the one-shot "migrate" Compose service.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
