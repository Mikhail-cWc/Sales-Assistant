.PHONY: proto clean install-tools

API_DIR := api
PROTO_DIR := $(API_DIR)/proto
GEN_DIR := gen
GO_ROOT_DIR := go
GO_GEN_DIR := go/$(GEN_DIR)
PY_GEN_DIR := $(API_DIR)/$(GEN_DIR)/py
PROTO_FILES := $(shell find $(PROTO_DIR) -name '*.proto')

DOCKER_REGISTRY ?= crpnlqhd9j38md2rro72
GOARCH ?= amd64
GOOS ?= linux
VER := $(shell date +%Y%m%d%H%M%S)

proto-go:
	@echo "Generating Go code from proto files..."
	@mkdir -p $(GO_ROOT_DIR)
	@mkdir -p $(GO_GEN_DIR)
	protoc \
		--go_out=$(GO_GEN_DIR) \
		--go_opt=paths=source_relative \
		--go-grpc_out=$(GO_GEN_DIR) \
		--go-grpc_opt=paths=source_relative \
		--proto_path=$(PROTO_DIR) \
		$(PROTO_DIR)/assistant/v1/message/*.proto \
		$(PROTO_DIR)/assistant/v1/chat/*.proto \
		$(PROTO_DIR)/assistant/v1/agent/*.proto \
		$(PROTO_DIR)/assistant/v1/user/*.proto

proto-python:
	@echo "Generating Python code from proto files..."
	@mkdir -p $(PY_GEN_DIR)
	python3 -m grpc_tools.protoc \
		-I$(PROTO_DIR) \
		--python_out=$(PY_GEN_DIR) \
		--grpc_python_out=$(PY_GEN_DIR) \
		--pyi_out=$(PY_GEN_DIR) \
		--proto_path=$(PROTO_DIR) \
		$(PROTO_DIR)/assistant/v1/message/*.proto \
		$(PROTO_DIR)/assistant/v1/chat/*.proto \
		$(PROTO_DIR)/assistant/v1/agent/*.proto \
		$(PROTO_DIR)/assistant/v1/user/*.proto
	@touch $(PY_GEN_DIR)/__init__.py
	@touch $(PY_GEN_DIR)/assistant/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/message/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/chat/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/agent/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/user/__init__.py

proto-descriptor:
	@echo "Generating proto descriptor for Envoy..."
	@mkdir -p deploy/files/envoy
	protoc \
		--include_imports \
		--descriptor_set_out=deploy/files/envoy/proto.pb \
		--proto_path=$(PROTO_DIR) \
		$(PROTO_DIR)/assistant/v1/message/*.proto \
		$(PROTO_DIR)/assistant/v1/chat/*.proto \
		$(PROTO_DIR)/assistant/v1/agent/*.proto \
		$(PROTO_DIR)/assistant/v1/user/*.proto

proto: proto-go proto-python proto-descriptor

clean:
	@echo "Cleaning generated files..."
	rm -rf $(GO_GEN_DIR)
	rm -rf $(PY_GEN_DIR)

install-tools:
	@echo "Installing protoc plugins..."
	go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
	go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
	pip3 install grpcio-tools

build_chat_service_linux:
	cd go && GOOS=$(GOOS) GOARCH=$(GOARCH) go build -o chat-service cmd/chat-service/main.go

build_chat_service_docker: build_chat_service_linux
	mv go/chat-service docker/chat-service && \
	cd docker/chat-service && \
	cp -r ../../database/migrations . && \
	docker build . -t "cr.yandex/$(DOCKER_REGISTRY)/chat-service:$(VER)" --platform linux/amd64 && \
	rm chat-service && rm -rf migrations

upload_chat_service_docker: build_chat_service_docker
	docker push "cr.yandex/$(DOCKER_REGISTRY)/chat-service:$(VER)"

build_rag_service_docker:
	docker build -f services/rag-service/Dockerfile . -t "cr.yandex/$(DOCKER_REGISTRY)/rag-service:$(VER)" --platform linux/amd64

upload_rag_service_docker: build_rag_service_docker
	docker push "cr.yandex/$(DOCKER_REGISTRY)/rag-service:$(VER)"

chat_service: build_chat_service_docker upload_chat_service_docker

build_agent_service_docker:
	docker build -f docker/agent-service/Dockerfile -t "cr.yandex/$(DOCKER_REGISTRY)/agent-service:$(VER)" --platform linux/amd64 .

upload_agent_service_docker: build_agent_service_docker
	docker push "cr.yandex/$(DOCKER_REGISTRY)/agent-service:$(VER)"

agent_service: build_agent_service_docker upload_agent_service_docker
