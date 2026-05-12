FROM golang:1.24.7-bookworm AS build

WORKDIR /src/go

COPY go/go.mod go/go.sum ./
RUN go mod download

COPY go ./
RUN CGO_ENABLED=0 GOOS=linux go build -o /out/chat-service ./cmd/chat-service

FROM debian:bookworm-slim

RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /opt/chat-service

COPY --from=build /out/chat-service /opt/chat-service/chat-service
COPY database/migrations /opt/chat-service/migrations

EXPOSE 50051

CMD ["/opt/chat-service/chat-service", "-c", "/etc/sales-assistant/chat-service.yaml"]
