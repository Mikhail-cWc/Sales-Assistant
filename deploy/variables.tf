variable "folder_id" {
  type    = string
  default = "b1gf6b43l8pvr2r7nfim"
}

variable "network_id" {
  type    = string
  default = "enp40knf2ivb4jmq8g8g"
}

variable "subnet_zone" {
  type    = string
  default = "ru-central1-a"
}

variable "subnet_id" {
  type    = string
  default = "e9bor5ncl4qga3pmi485"
}

variable "k8s-node-group" {
  type = object({
    platform_id = optional(string, "standard-v1")
    cores = optional(number, 1)
    memory = optional(number, 4)
    size = optional(number, 1)
  })
}

variable "versions" {
  type = object({
    chat-service = string
    agent-service  = string
  })
}

variable "database" {
  type = object({
    host = string
    port = number
    name = string
    user = string
  })
}

variable "agent" {
  type = object({
    address = string
    port    = number
  })
  default = {
    address = "agent-service:50052"
    port    = 50052
  }
}

variable "port" {
  type = number
  default = 50051
}

variable "chat" {
  type = object({
    context_size = number
  })
  default = {
    context_size = 10
  }
}

variable "agent_llm" {
  type = object({
    api_key     = string
    model       = string
    base_url    = string
    timeout     = string
    max_retries = string
  })
  default = {
    api_key     = ""
    model       = "minimax/minimax-m2.7"
    base_url    = "https://openrouter.ai/api/v1"
    timeout     = "60"
    max_retries = "3"
  }
}

variable "agent_embeddings" {
  type = object({
    api_key     = string
    model       = string
    base_url    = string
    timeout     = string
    max_retries = string
    vector_size = string
  })
  default = {
    api_key     = ""
    model       = "text-embedding-3-small"
    base_url    = "https://openrouter.ai/api/v1"
    timeout     = "60"
    max_retries = "3"
    vector_size = "1024"
  }
}

variable "agent_qdrant" {
  type = object({
    url = string
  })
  default = {
    url = "http://qdrant:6333"
  }
}

variable "agent_config" {
  type = object({
    default_top_k      = string
    cache_enabled      = string
    cache_threshold    = string
    grpc_max_workers   = string
    langfuse_base_url   = string
    langfuse_enabled    = string
  })
  default = {
    default_top_k      = "5"
    cache_enabled      = "false"
    cache_threshold    = "0.85"
    grpc_max_workers   = "10"
    langfuse_base_url   = "http://158.160.211.47:3000"
    langfuse_enabled    = "true"
  }
}

variable "agent_wb" {
  type = object({
    enabled = string
    source_mode = string
  })
  default = {
    enabled = "true"
    source_mode = "synthetic"
  }
}

variable "agent_security_classifier" {
  type = object({
    enabled = bool
    timeout = string
    model = string
  })
  default = {
    enabled = "false"
    timeout = "15000"
    model = "moonshotai/kimi-k2"
  }
}

