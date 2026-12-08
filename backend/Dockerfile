FROM python:3.12-slim

WORKDIR /app

RUN useradd --create-home --uid 1000 appuser

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8080

# Start as root so we can chown the mounted volume, then drop to appuser.
CMD ["sh", "-c", "mkdir -p /data && chown -R appuser:appuser /data && exec su appuser -s /bin/sh -c 'uvicorn main:app --host 0.0.0.0 --port 8080'"]
