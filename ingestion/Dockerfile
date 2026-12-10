# Ingestion (WG-24). À construire depuis la RACINE du dépôt : docker build -f ingestion/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY ingestion/requirements.txt .
# Versions et empreintes figées par requirements.txt, paquets binaires uniquement (aucun script d'installation)
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.txt
# Même arborescence que le dépôt : le modèle du message (schemas) et les tables (db/init)
COPY schemas/ schemas/
COPY ingestion/ ingestion/
COPY db/init/ db/init/
# Le script ne tourne pas en root
RUN useradd --no-create-home --shell /usr/sbin/nologin app
USER app
CMD ["python", "-m", "ingestion.subscriber"]
