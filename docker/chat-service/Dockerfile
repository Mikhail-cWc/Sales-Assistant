FROM debian:bookworm-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt/chat-service

COPY chat-service /opt/chat-service/chat-service
COPY migrations /opt/chat-service/migrations

EXPOSE 50051

CMD ["/opt/chat-service/chat-service", "-c", "/etc/sales-assistant/chat-service.yaml"]
