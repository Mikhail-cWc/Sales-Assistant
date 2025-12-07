USER_NAME ?= $(shell whoami)
GENERATED_DIR ?= generated
USER_PASSWORD ?= userpassword

PG_USER ?= pguser
PG_PASSWORD ?= pgpassword
SERVER_HOST ?= localhost
SERVER_PORT ?= 50051
DATABASE_HOST ?= localhost
DATABASE_PORT ?= 5433
DATABASE_NAME ?= postgres
DATABASE_SSL_MODE ?= disable
DATABASE_MIGRATIONS_PATH ?= ../../../database/migrations
RAG_ADDRESS ?= localhost:50052
RAG_TLS_ENABLED ?= false
RAG_CERT_FILE ?= ""
RAG_KEY_FILE ?= ""
RAG_CA_FILE ?= ""
RAG_CONNECTION_TIMEOUT ?= 10
RAG_REQUEST_TIMEOUT ?= 30
RAG_MAX_MESSAGE_SIZE ?= 4194304
RAG_KEEPALIVE_TIME ?= 600
RAG_KEEPALIVE_TIMEOUT ?= 20

generate: generate-db-env generate-config

generate-db-env:
	@echo "+ $@"
	echo "POSTGRES_USER=$(PG_USER)" > $(GENERATED_DIR)/db.env
	echo "POSTGRES_PASSWORD=$(PG_PASSWORD)" >> $(GENERATED_DIR)/db.env

generate-config:
	@echo "+ $@"
	mkdir -p $(GENERATED_DIR)
	cp chat-service.yaml.template $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{server_host}/$(SERVER_HOST)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{server_port}/$(SERVER_PORT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_host}/$(DATABASE_HOST)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_port}/$(DATABASE_PORT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_user}/$(PG_USER)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_password}/$(PG_PASSWORD)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_name}/$(DATABASE_NAME)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_ssl_mode}/$(DATABASE_SSL_MODE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s|{database_migrations_path}|$(abspath $(DATABASE_MIGRATIONS_PATH))|g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_address}/$(RAG_ADDRESS)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_tls_enabled}/$(RAG_TLS_ENABLED)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_cert_file}/$(RAG_CERT_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_key_file}/$(RAG_KEY_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_ca_file}/$(RAG_CA_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_connection_timeout}/$(RAG_CONNECTION_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_request_timeout}/$(RAG_REQUEST_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_max_message_size}/$(RAG_MAX_MESSAGE_SIZE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_keepalive_time}/$(RAG_KEEPALIVE_TIME)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{rag_keepalive_timeout}/$(RAG_KEEPALIVE_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
	rm -f $(GENERATED_DIR)/chat-service.yaml.bak

docker_up:
	@echo "+ $@"
	cd docker && \
	docker compose build && \
	docker compose up -d

test_database:
	export DB_HOST=$(DATABASE_HOST) && \
	export DB_PORT=$(DATABASE_PORT) && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=$(DATABASE_NAME) && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/database -v

test_chat_service:
	@echo "Starting RAG service in background..."
	cd .. && cd go && go run ./cmd/rag-service > /dev/null 2>&1 &
	export DB_HOST=$(DATABASE_HOST) && \
	export DB_PORT=$(DATABASE_PORT) && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=$(DATABASE_NAME) && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/service/chat -v
	pkill -f "rag-service" || true

test: test_database test_chat_service

run-chat-client:
	cd .. && cd go && go run ./cmd/chat-client

run-all: generate-config
	@echo "Starting RAG service in background..."
	cd ../go && go run ./cmd/rag-service > /dev/null 2>&1 &
	@echo "Starting chat service in background..."
	cd ../go && go run ./cmd/chat-service -c ../dev/$(GENERATED_DIR)/chat-service.yaml > /dev/null 2>&1 &
	@echo "Waiting for services to start..."
	sleep 5
	@echo "Running chat client..."
	cd ../go && go run ./cmd/chat-client
	@echo "Stopping services..."
	pkill -f "rag-service" || true
	pkill -f "chat-service" || true

.PHONY: run-chat-client run-all