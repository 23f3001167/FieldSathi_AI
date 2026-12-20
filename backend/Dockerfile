FROM python:3.12-slim AS build
WORKDIR /build
COPY backend/requirements.txt .
RUN pip install --prefix=/install --no-cache-dir -r requirements.txt
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends libglib2.0-0 libgl1 libgomp1 fonts-dejavu-core && rm -rf /var/lib/apt/lists/* && useradd -m field
WORKDIR /srv
COPY --from=build /install /usr/local
COPY backend backend
COPY taskpacks taskpacks
COPY data data
COPY alembic.ini .
RUN mkdir -p var/models && chown -R field:field var
USER field
CMD ["sh","-ec","alembic upgrade head && if [ \"$$DEMO\" = true ]; then python -m backend.app.seed; fi && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8110 --no-access-log"]
