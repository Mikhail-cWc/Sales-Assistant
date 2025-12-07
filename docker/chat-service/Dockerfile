FROM cr.yandex/mirror/ubuntu:latest

RUN apt-get update && apt-get install -y curl wget ca-certificates

RUN mkdir -p ~/.postgresql && \
    wget "https://storage.yandexcloud.net/cloud-certs/CA.pem" \
        --output-document ~/.postgresql/root.crt && \
    chmod 0600 ~/.postgresql/root.crt

COPY chat-service /opt/chat-service/chat-service
COPY migrations /opt/chat-service/migrations

WORKDIR /opt/chat-service

