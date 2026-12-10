# Capteurs virtuels (WG-22). À construire depuis la RACINE du dépôt : docker build -f simulator/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY simulator/requirements.txt .
# Versions et empreintes figées par requirements.txt, paquets binaires uniquement (aucun script d'installation)
RUN pip install --no-cache-dir --only-binary :all: --require-hashes -r requirements.txt
# Même arborescence que le dépôt : le script ne lit que simulation/config et simulation/results
COPY simulator/virtual_sensors.py simulator/virtual_sensors.py
COPY simulation/config/sensors.json simulation/config/sensors.json
COPY simulation/results/wg20_results.csv simulation/results/wg20_results.csv
ENV MQTT_HOST=mosquitto
# Le script ne tourne pas en root
RUN useradd --no-create-home --shell /usr/sbin/nologin app
USER app
CMD ["python", "simulator/virtual_sensors.py", "--loop"]
