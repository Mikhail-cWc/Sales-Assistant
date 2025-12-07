.PHONY: proto clean install-tools

API_DIR := api
PROTO_DIR := $(API_DIR)/proto
GEN_DIR := gen
GO_ROOT_DIR := go
PY_ROOT_DIR := py
GO_GEN_DIR := go/$(GEN_DIR)
PY_GEN_DIR := py/$(GEN_DIR)
PROTO_FILES := $(shell find $(PROTO_DIR) -name '*.proto')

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
		$(PROTO_DIR)/assistant/v1/rag/*.proto

proto-python:
	@echo "Generating Python code from proto files..."
	@mkdir -p $(PY_ROOT_DIR)
	@mkdir -p $(PY_GEN_DIR)
	python3 -m grpc_tools.protoc \
		-I$(PROTO_DIR) \
		--python_out=$(PY_GEN_DIR) \
		--grpc_python_out=$(PY_GEN_DIR) \
		--pyi_out=$(PY_GEN_DIR) \
		--proto_path=$(PROTO_DIR) \
		$(PROTO_DIR)/assistant/v1/message/*.proto \
		$(PROTO_DIR)/assistant/v1/chat/*.proto \
		$(PROTO_DIR)/assistant/v1/rag/*.proto
	@touch $(PY_GEN_DIR)/__init__.py
	@touch $(PY_GEN_DIR)/assistant/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/message/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/chat/__init__.py
	@touch $(PY_GEN_DIR)/assistant/v1/rag/__init__.py

proto: proto-go proto-python

clean:
	@echo "Cleaning generated files..."
	rm -rf $(GO_GEN_DIR)
	rm -rf $(PY_GEN_DIR)

install-tools:
	@echo "Installing protoc plugins..."
	go install google.golang.org/protobuf/cmd/protoc-gen-go@latest
	go install google.golang.org/grpc/cmd/protoc-gen-go-grpc@latest
	pip3 install -r requirements.txt

all: clean proto

