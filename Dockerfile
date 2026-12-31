FROM python:3.13-slim
WORKDIR /srv
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
USER nobody
# --preload : les tables sont créées une seule fois, avant le lancement des workers
CMD ["gunicorn", "--no-control-socket", "--preload", "--workers", "2", "--bind", "0.0.0.0:5000", "app:create_app()"]
