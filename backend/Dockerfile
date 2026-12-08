# TrustPass API + publication worker image (same image, different command). Build context: repository root.
# Runs from source (not pip-installed) because the passport schemas are read from ../contracts/schemas.
FROM python:3.12.16-slim@sha256:5e2bdb1b0d542d5039cffb8181c65930093949194a65c365dfb1b0fe13a4fa5b

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /srv/backend
# Dependencies first (layer cache). constraints.txt = exact versions the test suite passed with.
COPY backend/pyproject.toml backend/constraints.txt ./
RUN python - <<'PY' > /tmp/requirements.txt
import tomllib
print("\n".join(tomllib.load(open("pyproject.toml", "rb"))["project"]["dependencies"]))
PY
RUN pip install -r /tmp/requirements.txt -c constraints.txt

COPY contracts/schemas /srv/contracts/schemas
COPY backend/alembic.ini ./
COPY backend/migrations ./migrations
COPY backend/app ./app

RUN useradd --system --uid 10001 --no-create-home trustpass
USER trustpass

EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=20s --retries=5 \
  CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/api/v1/health/live', timeout=2).status == 200 else 1)"]

# --proxy-headers: client IP for the login throttle comes from nginx (the API is reachable only through nginx).
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--proxy-headers", "--forwarded-allow-ips", "*"]
