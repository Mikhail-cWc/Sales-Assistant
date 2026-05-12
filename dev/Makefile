USER_NAME ?= $(shell whoami)
GENERATED_DIR ?= generated
USER_PASSWORD ?= userpassword
DOCKER_COMPOSE ?= docker compose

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
DATABASE_PASSWORD_CONFIG_PATH ?= $(DATABASE_PASSWORD_PATH)
DATABASE_MIGRATIONS_CONFIG_PATH ?= $(DATABASE_MIGRATIONS_PATH)
CHAT_CONTEXT_SIZE ?= 10
JWT_SECRET ?= $(shell openssl rand -hex 32)
JWT_SECRET_PATH ?= $(GENERATED_DIR)/jwt.secret
JWT_SECRET_CONFIG_PATH ?= $(JWT_SECRET_PATH)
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
CHAT_SERVICE_CONFIG_PATH ?= $(GENERATED_DIR)/chat-service.yaml

generate: generate-db-env generate-config

generate-db-env:
	@echo "+ $@"
	mkdir -p $(GENERATED_DIR)
	@if [ ! -f $(GENERATED_DIR)/db.env ]; then \
		echo "POSTGRES_USER=$(PG_USER)" > $(GENERATED_DIR)/db.env; \
		echo "POSTGRES_PASSWORD=$(PG_PASSWORD)" >> $(GENERATED_DIR)/db.env; \
	fi
	@if [ ! -f $(DATABASE_PASSWORD_PATH) ]; then echo $(PG_PASSWORD) > $(DATABASE_PASSWORD_PATH); fi

generate-config:
	@echo "+ $@"
	mkdir -p $(GENERATED_DIR)
	@if [ ! -f $(JWT_SECRET_PATH) ]; then echo $(JWT_SECRET) > $(JWT_SECRET_PATH); fi
	cp chat-service.yaml.template $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{server_host}/$(SERVER_HOST)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{server_port}/$(SERVER_PORT)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{database_host}/$(DATABASE_HOST)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{database_port}/$(DATABASE_PORT)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{database_user}/$(PG_USER)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s|{database_password_path}|$(abspath $(DATABASE_PASSWORD_CONFIG_PATH))|g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{database_name}/$(DATABASE_NAME)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{database_ssl_mode}/$(DATABASE_SSL_MODE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s|{database_migrations_path}|$(abspath $(DATABASE_MIGRATIONS_CONFIG_PATH))|g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{chat_context_size}/$(CHAT_CONTEXT_SIZE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s|{jwt_secret_path}|$(abspath $(JWT_SECRET_CONFIG_PATH))|g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_address}/$(AGENT_ADDRESS)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_tls_enabled}/$(AGENT_TLS_ENABLED)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_cert_file}/$(AGENT_CERT_FILE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_key_file}/$(AGENT_KEY_FILE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_ca_file}/$(AGENT_CA_FILE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_connection_timeout}/$(AGENT_CONNECTION_TIMEOUT)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_request_timeout}/$(AGENT_REQUEST_TIMEOUT)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_max_message_size}/$(AGENT_MAX_MESSAGE_SIZE)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_keepalive_time}/$(AGENT_KEEPALIVE_TIME)/g" $(CHAT_SERVICE_CONFIG_PATH)
	sed -i.bak "s/{agent_keepalive_timeout}/$(AGENT_KEEPALIVE_TIMEOUT)/g" $(CHAT_SERVICE_CONFIG_PATH)
	rm -f $(CHAT_SERVICE_CONFIG_PATH).bak

generate-docker-config:
	@echo "+ $@"
	$(MAKE) generate-config \
		SERVER_HOST=0.0.0.0 \
		DATABASE_HOST=db \
		DATABASE_PORT=5432 \
		DATABASE_PASSWORD_CONFIG_PATH=/run/secrets/db.password \
		DATABASE_MIGRATIONS_CONFIG_PATH=/opt/chat-service/migrations \
		JWT_SECRET_CONFIG_PATH=/run/secrets/jwt.secret \
		AGENT_ADDRESS=agent-service:50052 \
		CHAT_SERVICE_CONFIG_PATH=$(GENERATED_DIR)/chat-service.docker.yaml

bootstrap:
	@echo "+ $@"
	@if [ ! -f docker/.env ]; then cp docker/.env.example docker/.env; fi
	@if [ ! -f ../frontend/.env ]; then cp ../frontend/.env.example ../frontend/.env; fi
	$(MAKE) generate-db-env
	$(MAKE) generate-config
	$(MAKE) generate-docker-config

up: bootstrap
	@echo "+ $@"
	cd docker && LANGFUSE_ENABLED=false $(DOCKER_COMPOSE) up -d --build

up-tracing: bootstrap
	@echo "+ $@"
	cd docker && LANGFUSE_ENABLED=true $(DOCKER_COMPOSE) --profile tracing up -d --build

down:
	@echo "+ $@"
	cd docker && $(DOCKER_COMPOSE) down

logs:
	@echo "+ $@"
	cd docker && $(DOCKER_COMPOSE) logs -f

ps:
	@echo "+ $@"
	cd docker && $(DOCKER_COMPOSE) ps

restart:
	@echo "+ $@"
	cd docker && $(DOCKER_COMPOSE) restart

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
	generate-docker-config bootstrap up up-tracing down logs ps restart \
	docker_up test test_database test_chat_service test_user_service
