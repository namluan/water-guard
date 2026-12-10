# Image de l'API FastAPI (WG-69), aussi utilisée pour le script de fausses mesures
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
# Versions et empreintes figées (requirements.txt), paquets binaires uniquement
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.txt
COPY app ./app
COPY scripts ./scripts
# L'application ne tourne pas en root
RUN useradd --no-create-home --shell /usr/sbin/nologin app
USER app
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
