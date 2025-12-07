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
DATABASE_MIGRATIONS_PATH ?= ../database/migrations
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

generate-secrets: ## Сгенерировать секретные ключи
	@echo "Секретные ключи для .env файла:"
	@echo ""
	@echo "ENCRYPTION_KEY:"
	@openssl rand -hex 32
	@echo ""
	@echo "NEXTAUTH_SECRET:"
	@openssl rand -hex 32
	@echo ""
	@echo "SALT:"
	@openssl rand -hex 16
	@echo ""
	@echo "Скопируйте эти значения в .env файл"

generate-langfuse-keys: ## Сгенерировать ключи для автоматической инициализации Langfuse
	@echo "🔑 Генерация ключей для автоматической инициализации Langfuse..."
	@echo ""
	@ORG_ID=$$(openssl rand -hex 8); \
	PROJECT_ID=$$(openssl rand -hex 8); \
	PUBLIC_KEY=$$(openssl rand -hex 16); \
	SECRET_KEY=$$(openssl rand -hex 16); \
	PASSWORD=$$(openssl rand -base64 16 | tr -d "=+/" | cut -c1-16); \
	echo "Сгенерированные ключи (добавьте в .env):"; \
	echo ""; \
	echo "# Организация"; \
	echo "LANGFUSE_INIT_ORG_ID=org-$$ORG_ID"; \
	echo "LANGFUSE_INIT_ORG_NAME=MyOrganization"; \
	echo ""; \
	echo "# Проект"; \
	echo "LANGFUSE_INIT_PROJECT_ID=proj-$$PROJECT_ID"; \
	echo "LANGFUSE_INIT_PROJECT_NAME=Sales Assistant"; \
	echo "LANGFUSE_INIT_PROJECT_PUBLIC_KEY=pk-lf-$$PUBLIC_KEY"; \
	echo "LANGFUSE_INIT_PROJECT_SECRET_KEY=sk-lf-$$SECRET_KEY"; \
	echo ""; \
	echo "# Пользователь"; \
	echo "LANGFUSE_INIT_USER_EMAIL=admin@example.com"; \
	echo "LANGFUSE_INIT_USER_NAME=Admin User"; \
	echo "LANGFUSE_INIT_USER_PASSWORD=$$PASSWORD"; \
	echo ""; \
	echo "📝 Скопируйте эти значения в секцию Auto-initialization в .env файле"; \
	echo "   и раскомментируйте их (уберите символы #)"; \
	echo ""; \
	echo "💡 После этого используйте те же ключи для RAG сервиса:"; \
	echo "   LANGFUSE_PUBLIC_KEY=\$${LANGFUSE_INIT_PROJECT_PUBLIC_KEY}"; \
	echo "   LANGFUSE_SECRET_KEY=\$${LANGFUSE_INIT_PROJECT_SECRET_KEY}"; \
	echo ""; \
	echo "✅ БЕЗОПАСНОСТЬ: При повторных запусках Langfuse НЕ перезапишет"; \
	echo "   существующие ресурсы. Можно безопасно оставлять эти переменные в .env"

.PHONY: generate-secrets generate-langfuse-keys run-chat-client run-all generate generate-db-env generate-config \
	docker_up docker_down docker_restart docker_logs docker_ps \
	docker_up_all docker_up_infra docker_build_rag docker_restart_rag \
	docker_logs_rag docker_clean test test_database test_chat_service