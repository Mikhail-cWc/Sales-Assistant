
export interface StreamStep {
  text: string;
  done: boolean;
}

export interface Source {
  label: string;
  url: string;
  emoji?: string;
}

export interface Message {
  id: string;
  role: "user" | "bot";
  content: string;
  timestamp: number;
  isStreaming?: boolean;
  isError?: boolean;
  steps?: StreamStep[];
  sources?: Source[];
  reaction?: "like" | "dislike" | null;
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

// ==================== Auth Types ====================

/**
 * Данные пользователя после авторизации
 */
export interface User {
  username: string;
}

/**
 * Данные для входа
 */
export interface LoginCredentials {
  username: string;
  password: string;
}

/**
 * Данные для регистрации
 */
export interface RegisterCredentials {
  username: string;
  password: string;
}

/**
 * Ответ от API при login/register
 */
export interface AuthResponse {
  token: string;
}
