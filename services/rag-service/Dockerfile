FROM python:3.11-slim

WORKDIR /app

ENV PYTHONPATH="/app/api/gen/py:${PYTHONPATH}"

RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

COPY services/rag-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

RUN mkdir -p /app/api/gen/py && \
    touch /app/api/__init__.py && \
    touch /app/api/gen/__init__.py && \
    touch /app/api/gen/py/__init__.py
COPY py/gen/. /app/api/gen/py/

COPY services/rag-service /app

EXPOSE 50052

CMD ["python", "-m", "app.main"]

