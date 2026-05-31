resource "kubernetes_deployment" "agent-service-k8s-agent-service-deployment" {
  depends_on = [
    yandex_kubernetes_cluster.assistant,
    yandex_kubernetes_node_group.assistant-k8s-node-group
  ]

  metadata {
    name = "agent-service"
    labels = {
      name = "agent-service"
    }
  }

  spec {
    replicas = 2

    selector {
      match_labels = {
        name = "agent-service"
      }
    }

    template {
      metadata {
        name = "agent-service"

        labels = {
          name = "agent-service"
        }
      }

      spec {
        container {
          name              = "agent-service"
          image = format("cr.yandex/crpnlqhd9j38md2rro72/agent-service:%s", var.versions.agent-service)
          image_pull_policy = "IfNotPresent"

          port {
            container_port = var.agent.port
          }

          # Environment variables for agent service configuration
          env {
            name = "LLM_API_KEY"
            value_from {
              secret_key_ref {
                name = "agent-service-secrets"
                key  = "llm-api-key"
              }
            }
          }

          env {
            name = "EMBEDDINGS_API_KEY"
            value_from {
              secret_key_ref {
                name = "agent-service-secrets"
                key  = "embeddings-api-key"
              }
            }
          }

          env {
            name = "QDRANT_URL"
            value_from {
              secret_key_ref {
                name = "agent-service-secrets"
                key  = "qdrant-url"
              }
            }
          }

          env {
            name = "LLM_MODEL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "llm-model"
              }
            }
          }

          env {
            name = "LLM_BASE_URL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "llm-base-url"
              }
            }
          }

          env {
            name = "EMBEDDINGS_MODEL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "embeddings-model"
              }
            }
          }

          env {
            name = "EMBEDDINGS_BASE_URL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "embeddings-base-url"
              }
            }
          }

          env {
            name = "agent_DEFAULT_TOP_K"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "agent-default-top-k"
              }
            }
          }

          env {
            name = "GRPC_PORT"
            value = var.agent.port
          }
          
          env {
            name = "EMBEDDINGS_VECTOR_SIZE"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "embeddings-vector-size"
              }
            }
          }
          
          env {
            name = "LLM_TIMEOUT"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "llm-timeout"
              }
            }
          }
          
          env {
            name = "LLM_MAX_RETRIES"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "llm-max-retries"
              }
            }
          }
          
          env {
            name = "EMBEDDINGS_TIMEOUT"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "embeddings-timeout"
              }
            }
          }
          
          env {
            name = "EMBEDDINGS_MAX_RETRIES"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "embeddings-max-retries"
              }
            }
          }
          
          env {
            name = "agent_CACHE_ENABLED"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "agent-cache-enabled"
              }
            }
          }
          
          env {
            name = "agent_CACHE_THRESHOLD"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "agent-cache-threshold"
              }
            }
          }
          
          env {
            name = "GRPC_MAX_WORKERS"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "grpc-max-workers"
              }
            }
          }
          
          env {
            name = "LANGFUSE_BASE_URL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "langfuse-base-url"
              }
            }
          }

          env {
            name = "WB_INTEGRATION_ENABLED"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "wb-enabled"
              }
            }
          }

          env {
            name = "WB_SOURCE_MODE"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "wb-source-mode"
              }
            }
          }
          
          env {
            name = "SECURITY_CLASSIFIER_TIMEOUT"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "security-classifier-timeout"
              }
            }
          }
          
          env {
            name = "SECURITY_CLASSIFIER_MODEL"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "security-classifier-model"
              }
            }
          }

          env {
            name = "LANGFUSE_ENABLED"
            value = var.agent_config.langfuse_enabled
          }

          env {
            name = "LANGFUSE_SECRET_KEY"
            value_from {
              secret_key_ref {
                name = "agent-service-secrets"
                key  = "langfuse-secret-key"
              }
            }
          }

          env {
            name = "LANGFUSE_PUBLIC_KEY"
            value_from {
              secret_key_ref {
                name = "agent-service-secrets"
                key  = "langfuse-public-key"
              }
            }
          }

          env {
            name = "SECURITY_ENABLED"
            value_from {
              config_map_key_ref {
                name = kubernetes_config_map.agent-service_config.metadata.0.name
                key  = "security-enabled"
              }
            }
          }
        }
      }
    }
  }
}

resource "kubernetes_config_map" "agent-service_config" {
  metadata {
    name = "agent-service-config"
  }

  data = {
    "llm-model"              = var.agent_llm.model
    "llm-base-url"           = var.agent_llm.base_url
    "llm-timeout"            = var.agent_llm.timeout
    "llm-max-retries"        = var.agent_llm.max_retries
    "embeddings-model"       = var.agent_embeddings.model
    "embeddings-base-url"    = var.agent_embeddings.base_url
    "embeddings-timeout"     = var.agent_embeddings.timeout
    "embeddings-max-retries" = var.agent_embeddings.max_retries
    "embeddings-vector-size" = var.agent_embeddings.vector_size
    "agent-default-top-k"    = var.agent_config.default_top_k
    "agent-cache-enabled"    = var.agent_config.cache_enabled
    "agent-cache-threshold"  = var.agent_config.cache_threshold
    "grpc-max-workers"       = var.agent_config.grpc_max_workers
    "langfuse-base-url"      = var.agent_config.langfuse_base_url
    "langfuse-enabled"       = var.agent_config.langfuse_enabled

    "wb-enabled"     = var.agent_wb.enabled
    "wb-source-mode" = var.agent_wb.source_mode

    "security-enabled" = var.agent_security_classifier.enabled
    "security-classifier-timeout" = var.agent_security_classifier.timeout
    "security-classifier-model" = var.agent_security_classifier.model
  }
}

resource "kubernetes_service" "agent-service" {
  metadata {
    name = "agent-service"
    labels = {
      name = "agent-service"
    }
  }

  spec {
    selector = {
      name = "agent-service"
    }

    port {
      port        = var.agent.port
      target_port = var.agent.port
      protocol    = "TCP"
    }

    type = "ClusterIP"
  }
}