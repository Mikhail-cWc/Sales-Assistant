
/**
 * Представляет отдельное сообщение в диалоге
 */
export interface Message {
  id: string;
  role: "user" | "bot";
  content: string;
  timestamp: number;
  isStreaming?: boolean;
  isError?: boolean;
}

/**
 * Краткая информация о чате для отображения в списке боковой панели
 */
export interface ChatPreview {
  dialogId: string;
  title: string;
  createdAt?: string;
}

/**
 * Структура ответа API при запросе списка чатов
 */
export interface ChatResponse {
  dialogs: ChatPreview[];
  next_page_token?: string;
}
