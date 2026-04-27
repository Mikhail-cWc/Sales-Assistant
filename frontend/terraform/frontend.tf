resource "kubernetes_config_map" "frontend_config" {
  metadata {
    name = "frontend-config"
  }

  data = {
    "nginx.conf" = file("${path.module}/files/nginx.conf")
  }
}

resource "kubernetes_deployment" "frontend" {
  metadata {
    name = "frontend"
    labels = {
      app = "frontend"
    }
  }

  spec {
    replicas = var.replicas

    selector {
      match_labels = {
        app = "frontend"
      }
    }

    template {
      metadata {
        labels = {
          app = "frontend"
        }
      }

      spec {
        container {
          name              = "frontend"
          image             = format("ypvindor/frontend-service:%s", var.frontend_version)
          image_pull_policy = "Always"

          port {
            container_port = 80
          }

          volume_mount {
            name       = "nginx-config-volume"
            mount_path = "/etc/nginx/conf.d/default.conf"
            sub_path   = "nginx.conf" # Подменяем только один файл
          }
        }

        volume {
          name = "nginx-config-volume"
          config_map {
            name = kubernetes_config_map.frontend_config.metadata.0.name
          }
        }
      }
    }
  }
}

# 3. Service (LoadBalancer для внешнего доступа)
resource "kubernetes_service" "frontend" {
  metadata {
    name = "frontend-service"
  }

  spec {
    selector = {
      app = "frontend"
    }

    port {
      port        = 80
      target_port = 80
      protocol    = "TCP"
    }

    type = "LoadBalancer"
  }
}