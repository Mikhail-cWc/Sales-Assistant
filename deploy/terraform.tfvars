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

rag = {
    address = "localhost"
}

versions = {
  chat-service = "20251207160100"
}