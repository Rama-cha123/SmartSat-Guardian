FROM node:24-bookworm-slim AS web
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ .
RUN npm run build

FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1 OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 DEMO=0 RAW_DIR=/data/raw DATABASE_URL=sqlite:////data/aurora.db
COPY requirements.txt .
RUN pip install --no-cache-dir torch==2.16.0 --index-url https://download.pytorch.org/whl/cpu && pip install --no-cache-dir -r requirements.txt
COPY . .
COPY --from=web /web/dist frontend/dist
RUN useradd --create-home aurora && mkdir /data && chown aurora /data
USER aurora
EXPOSE 8000
HEALTHCHECK --start-period=45s CMD python -c "from urllib.request import urlopen;urlopen('http://localhost:8000/api/v1/health')"
CMD ["sh","-c","python -m alembic upgrade head && exec python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000"]
