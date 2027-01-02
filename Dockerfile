# NEXVO MODS — web panel + engine (24x7)
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8765 \
    HOST=0.0.0.0 \
    NEXVO_DATA_DIR=/data \
    CRAFTLAND_JWT_AUTOCHECK=0

WORKDIR /app

COPY server/requirements.txt /app/server/requirements.txt
RUN pip install --no-cache-dir -r /app/server/requirements.txt

COPY app/src/main/python /app/app/src/main/python
COPY web /app/web
COPY server /app/server

VOLUME ["/data"]
EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
  CMD python -c "import urllib.request,os;urllib.request.urlopen('http://127.0.0.1:%s/'%os.environ.get('PORT','8765'),timeout=4)" || exit 1

CMD ["python", "server/panel_server.py"]
