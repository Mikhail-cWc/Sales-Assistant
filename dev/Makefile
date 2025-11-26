USER_NAME ?= $(shell whoami)
GENERATED_DIR ?= generated
USER_PASSWORD ?= userpassword

PG_USER ?= pguser
PG_PASSWORD ?= pgpassword
SERVER_HOST ?= localhost
SERVER_PORT ?= 50051
DATABASE_HOST ?= localhost
DATABASE_PORT ?= 5432
DATABASE_NAME ?= postgres
DATABASE_SSL_MODE ?= disable
DATABASE_MIGRATIONS_PATH ?= ../../../database/migrations
RAG_ADDRESS ?= localhost:50052

generate: generate-db-env generate-config

generate-db-env:
	@echo "+ $@"
	echo "POSTGRES_USER=$(PG_USER)" > $(GENERATED_DIR)/db.env
	echo "POSTGRES_PASSWORD=$(PG_PASSWORD)" >> $(GENERATED_DIR)/db.env

generate-config:
	@echo "+ $@"
	mkdir -p config
	cp chat-service.yaml.template config/chat-service.yaml
	sed -i.bak "s/{server_host}/$(SERVER_HOST)/g" config/chat-service.yaml
	sed -i.bak "s/{server_port}/$(SERVER_PORT)/g" config/chat-service.yaml
	sed -i.bak "s/{database_host}/$(DATABASE_HOST)/g" config/chat-service.yaml
	sed -i.bak "s/{database_port}/$(DATABASE_PORT)/g" config/chat-service.yaml
	sed -i.bak "s/{database_user}/$(PG_USER)/g" config/chat-service.yaml
	sed -i.bak "s/{database_password}/$(PG_PASSWORD)/g" config/chat-service.yaml
	sed -i.bak "s/{database_name}/$(DATABASE_NAME)/g" config/chat-service.yaml
	sed -i.bak "s/{database_ssl_mode}/$(DATABASE_SSL_MODE)/g" config/chat-service.yaml
	sed -i.bak "s|{database_migrations_path}|$(DATABASE_MIGRATIONS_PATH)|g" config/chat-service.yaml
	sed -i.bak "s/{rag_address}/$(RAG_ADDRESS)/g" config/chat-service.yaml
	rm -f config/chat-service.yaml.bak

docker_up:
	@echo "+ $@"
	cd docker && \
	docker compose build && \
	docker compose up -d

test_database:
	export DB_HOST=localhost && \
	export DB_PORT=5432 && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=postgres && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/database -v

test_chat_service:
	export DB_HOST=localhost && \
	export DB_PORT=5432 && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=postgres && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/service/chat -v

test: test_database test_chat_service

run-chat-client:
	cd .. && cd go && go run ./cmd/chat-client

run-all: gen-configs
	@echo "Starting RAG service in background..."
	cd .. && cd go && go run ./cmd/rag-service > /dev/null 2>&1 &
	@echo "Starting chat service in background..."
	cd .. && cd go && go run ./cmd/chat-service -c ../dev/config/chat-service.yaml > /dev/null 2>&1 &
	@echo "Waiting for services to start..."
	sleep 3
	@echo "Running chat client..."
	cd .. && cd go && go run ./cmd/chat-client
	@echo "Stopping services..."
	pkill -f "rag-service" || true
	pkill -f "chat-service" || true

.PHONY: run-chat-client run-all