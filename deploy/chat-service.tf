resource "kubernetes_deployment" "chat-service-k8s-chat-service-deployment" {
  depends_on = [
    yandex_kubernetes_cluster.assistant,
    yandex_kubernetes_node_group.assistant-k8s-node-group
  ]

  metadata {
    name = "chat-service"
    labels = {
      name = "chat-service"
    }
  }

  spec {
    replicas = 2

    selector {
      match_labels = {
        name = "chat-service"
      }
    }

    template {
      metadata {
        name = "chat-service"

        labels = {
          name = "chat-service"
        }
      }

      spec {
        container {
          name              = "chat-service"
          image = format("cr.yandex/crpnlqhd9j38md2rro72/chat-service:%s", var.versions.chat-service)
          image_pull_policy = "IfNotPresent"

          command = [
            "./chat-service",
            "-c",
            "config/config.yaml",
          ]

          port {
            container_port = var.port
          }

          port {
            container_port = 2112
            name           = "metrics"
          }

          env {
            name = "DB_PASSWORD"
            value_from {
              secret_key_ref {
                name = "assistant-db"
                key  = "password"
              }
            }
          }


          volume_mount {
            mount_path = "/opt/chat-service/config"
            name       = "config-volume"
          }

        }

        volume {
          name = "config-volume"
          config_map {
            name = kubernetes_config_map.chat-service_config.metadata.0.name
          }
        }
      }
    }
  }
}

resource "kubernetes_config_map" "chat-service_config" {
  metadata {
    name = "chat-service-config"
  }

  data = {
    "config.yaml" = templatefile("files/chat-service-config.yaml", {
      server_port = var.port

      chat_context_size = var.chat.context_size

      database_host = var.database.host
      database_port = var.database.port
      database_name = var.database.name
      database_user = var.database.user

      agent_address = var.agent.address
    })
  }
}

resource "kubernetes_service" "chat-service" {
  metadata {
    name = "chat-service"
    labels = {
      name = "chat-service"
    }
  }

  spec {
    selector = {
      name = "chat-service"
    }

    port {
      name        = "grpc"
      port        = var.port
      target_port = var.port
      protocol    = "TCP"
    }

    port {
      name        = "metrics"
      port        = 2112
      target_port = "2112"
      protocol    = "TCP"
    }

    type = "ClusterIP"
  }
}

resource "kubernetes_deployment" "envoy-proxy" {
  metadata {
    name = "envoy-proxy"
    labels = {
      name = "envoy-proxy"
    }
  }

  spec {
    replicas = 2

    selector {
      match_labels = {
        name = "envoy-proxy"
      }
    }

    template {
      metadata {
        name = "envoy-proxy"
        labels = {
          name = "envoy-proxy"
        }
      }

      spec {
        container {
          name  = "envoy"
          image = "envoyproxy/envoy:v1.28.0"
          image_pull_policy = "IfNotPresent"

          port {
            container_port = 8080
          }

          port {
            container_port = 9901
          }

          volume_mount {
            mount_path = "/etc/envoy/envoy.yaml"
            name       = "envoy-config"
            sub_path   = "envoy.yaml"
          }

          volume_mount {
            mount_path = "/etc/envoy/proto.pb"
            name       = "proto-descriptor"
            sub_path   = "proto.pb"
          }
        }

        volume {
          name = "envoy-config"
          config_map {
            name = kubernetes_config_map.envoy_config.metadata.0.name
          }
        }

        volume {
          name = "proto-descriptor"
          config_map {
            name = kubernetes_config_map.proto_descriptor.metadata.0.name
          }
        }
      }
    }
  }
}

resource "kubernetes_config_map" "envoy_config" {
  metadata {
    name = "envoy-config"
  }

  data = {
    "envoy.yaml" = file("files/envoy/envoy.yaml")
  }
}

resource "kubernetes_config_map" "proto_descriptor" {
  metadata {
    name = "proto-descriptor"
  }

  binary_data = {
    "proto.pb" = filebase64("files/envoy/proto.pb")
  }
}

resource "kubernetes_service" "envoy-proxy" {
  metadata {
    name = "envoy-proxy"
    labels = {
      name = "envoy-proxy"
    }
  }

  spec {
    selector = {
      name = "envoy-proxy"
    }

    port {
      name        = "http"
      port        = 80
      target_port = 8080
      protocol    = "TCP"
    }

    port {
      name        = "https"
      port        = 443
      target_port = 8080
      protocol    = "TCP"
    }

    type = "LoadBalancer"
  }
}
