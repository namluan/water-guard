# Capteurs virtuels (WG-22). À construire depuis la RACINE du dépôt : docker build -f simulator/Dockerfile .
FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY simulator/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY simulator/virtual_sensors.py .
COPY simulation/config/sensors.json data/sensors.json
COPY simulation/results/wg20_results.csv data/wg20_results.csv
ENV SENSORS_FILE=/app/data/sensors.json \
    RESULTS_FILE=/app/data/wg20_results.csv \
    MQTT_HOST=mosquitto
# Le script ne tourne pas en root
RUN useradd --no-create-home --shell /usr/sbin/nologin app
USER app
CMD ["python", "virtual_sensors.py", "--loop"]
