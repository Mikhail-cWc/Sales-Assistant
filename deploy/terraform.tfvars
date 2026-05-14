k8s-node-group = {
  platform_id = "standard-v3"
  cores       = 2
  memory      = 8
  size        = 1
}

database = {
  host = "rc1b-6byyaq851eo4h8wd.mdb.yandexcloud.net"
  port = 6432
  name = "assistant"
  user = "assistant"
}

agent = {
    address = "agent-service:50052"
    port    = 50052
}

versions = {
  chat-service = "20260513151515"
  agent-service  = "20260513151116"
}

agent_llm = {
  api_key     = ""
  model       = "google/gemini-2.5-flash-lite"
  base_url    = "https://openrouter.ai/api/v1"
  timeout     = "60000"
  max_retries = "3"
}

agent_embeddings = {
  api_key     = ""
  model       = "baai/bge-m3"
  base_url    = "https://openrouter.ai/api/v1"
  timeout     = "60000"
  max_retries = "3"
  vector_size = "1024"
}

agent_qdrant = {
  url = "http://qdrant:6333"
}

agent_config = {
  default_top_k      = "5"
  cache_enabled      = "false"
  cache_threshold    = "0.85"
  grpc_max_workers   = "10"
  langfuse_base_url   = "http://158.160.211.47:3000"
  langfuse_enabled    = "false"
}
