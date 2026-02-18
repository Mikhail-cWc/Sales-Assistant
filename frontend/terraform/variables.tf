variable "frontend_version" {
  description = "Tag of the frontend docker image"
  type        = string
  default     = "v1"
}

variable "replicas" {
  description = "Number of pod replicas"
  type        = number
  default     = 2
}