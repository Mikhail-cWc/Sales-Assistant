USER_NAME ?= $(shell whoami)
GENERATED_DIR ?= generated
USER_PASSWORD ?= userpassword

PG_USER ?= pguser
PG_PASSWORD ?= pgpassword
SERVER_HOST ?= localhost
SERVER_PORT ?= 50051
DATABASE_HOST ?= localhost
DATABASE_PORT ?= 9432
DATABASE_NAME ?= postgres
DATABASE_SSL_MODE ?= disable
DATABASE_MIGRATIONS_PATH ?= ../database/migrations
DATABASE_PASSWORD_PATH ?= $(GENERATED_DIR)/db.password
CHAT_CONTEXT_SIZE ?= 10
JWT_SECRET ?= $(shell openssl rand -hex 32)
JWT_SECRET_PATH ?= $(GENERATED_DIR)/jwt.secret
AGENT_ADDRESS ?= localhost:50052
AGENT_TLS_ENABLED ?= false
AGENT_CERT_FILE ?= ""
AGENT_KEY_FILE ?= ""
AGENT_CA_FILE ?= ""
AGENT_CONNECTION_TIMEOUT ?= 10
AGENT_REQUEST_TIMEOUT ?= 30
AGENT_MAX_MESSAGE_SIZE ?= 4194304
AGENT_KEEPALIVE_TIME ?= 600
AGENT_KEEPALIVE_TIMEOUT ?= 20

generate: generate-db-env generate-config

generate-db-env:
	@echo "+ $@"
	echo "POSTGRES_USER=$(PG_USER)" > $(GENERATED_DIR)/db.env
	echo "POSTGRES_PASSWORD=$(PG_PASSWORD)" >> $(GENERATED_DIR)/db.env
	echo $(PG_PASSWORD) > $(DATABASE_PASSWORD_PATH)

generate-config:
	@echo "+ $@"
	mkdir -p $(GENERATED_DIR)
	echo $(JWT_SECRET) > $(GENERATED_DIR)/jwt.secret
	cp chat-service.yaml.template $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{server_host}/$(SERVER_HOST)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{server_port}/$(SERVER_PORT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_host}/$(DATABASE_HOST)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_port}/$(DATABASE_PORT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_user}/$(PG_USER)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s|{database_password_path}|$(abspath $(DATABASE_PASSWORD_PATH))|g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_name}/$(DATABASE_NAME)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{database_ssl_mode}/$(DATABASE_SSL_MODE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s|{database_migrations_path}|$(abspath $(DATABASE_MIGRATIONS_PATH))|g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{chat_context_size}/$(CHAT_CONTEXT_SIZE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s|{jwt_secret_path}|$(abspath $(JWT_SECRET_PATH))|g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_address}/$(AGENT_ADDRESS)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_tls_enabled}/$(AGENT_TLS_ENABLED)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_cert_file}/$(AGENT_CERT_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_key_file}/$(AGENT_KEY_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_ca_file}/$(AGENT_CA_FILE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_connection_timeout}/$(AGENT_CONNECTION_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_request_timeout}/$(AGENT_REQUEST_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_max_message_size}/$(AGENT_MAX_MESSAGE_SIZE)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_keepalive_time}/$(AGENT_KEEPALIVE_TIME)/g" $(GENERATED_DIR)/chat-service.yaml
	sed -i.bak "s/{agent_keepalive_timeout}/$(AGENT_KEEPALIVE_TIMEOUT)/g" $(GENERATED_DIR)/chat-service.yaml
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
	export DB_HOST=$(DATABASE_HOST) && \
	export DB_PORT=$(DATABASE_PORT) && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=$(DATABASE_NAME) && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/service/chat -v -run "TestChatService|TestAuthConfig"

test_user_service:
	export DB_HOST=$(DATABASE_HOST) && \
	export DB_PORT=$(DATABASE_PORT) && \
	export DB_USER=$(PG_USER) && \
	export DB_PASSWORD=$(PG_PASSWORD) && \
	export DB_NAME=$(DATABASE_NAME) && \
	export DB_MIGRATIONS_PATH=../../../database/migrations && \
	go clean -testcache && \
	cd ../go && go test ./internal/service/user -v

test: test_database test_chat_service test_user_service

run-chat-client:
	cd .. && cd go && go run ./cmd/chat-client

run-all: generate-config
	@echo "Starting chat service in background..."
	cd ../go && go run ./cmd/chat-service -c ../dev/$(GENERATED_DIR)/chat-service.yaml > /dev/null 2>&1 &
	@echo "Waiting for services to start..."
	sleep 5
	@echo "Running chat client..."
	cd ../go && go run ./cmd/chat-client
	@echo "Stopping services..."
	pkill -f "chat-service" || true

generate-secrets:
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

generate-langfuse-keys:
	@echo "Генерация ключей для автоматической инициализации Langfuse..."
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
	echo "Скопируйте эти значения в секцию Auto-initialization в .env файле"; \
	echo "и раскомментируйте их (уберите символы #)"

.PHONY: generate-secrets generate-langfuse-keys run-chat-client run-all generate generate-db-env generate-config \
	docker_up test test_database test_chat_service test_user_service
