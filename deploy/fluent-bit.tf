resource "yandex_logging_group" "assistant-logs" {
  name               = "assistant-logs"
  folder_id          = var.folder_id
  retention_period   = "72h"
}
