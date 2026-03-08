FROM cr.yandex/mirror/io/docker/python:3.11-slim

WORKDIR /app

ENV PYTHONPATH="/app/api/gen/py:${PYTHONPATH}"

RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY services/agent-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/api/gen/py && \
    touch /app/api/__init__.py && \
    touch /app/api/gen/__init__.py && \
    touch /app/api/gen/py/__init__.py
COPY api/gen/py/. /app/api/gen/py/

COPY services/agent-service /app

EXPOSE 50052

CMD ["python", "-m", "app.main"]
