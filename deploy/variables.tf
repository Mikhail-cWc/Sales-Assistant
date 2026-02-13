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
  })
}

variable "port" {
  type = number
  default = 50051
}
