USER_NAME ?= $(shell whoami)
GENERATED_DIR ?= generated
USER_PASSWORD ?= userpassword

PG_USER ?= pguser
PG_PASSWORD ?= pgpassword

generate:
	@echo "+ $@"
	echo "POSTGRES_USER=$(PG_USER)" > $(GENERATED_DIR)/db.env
	echo "POSTGRES_PASSWORD=$(PG_PASSWORD)" >> $(GENERATED_DIR)/db.env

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

test: test_database