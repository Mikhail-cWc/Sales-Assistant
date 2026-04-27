import { ApiError } from "../../../shared/api/client";

/**
 * Парсит ошибку от API и возвращает понятное сообщение на русском языке.
 * Поддерживает форматы gRPC-Gateway и обычные текстовые ошибки.
 */
export const getAuthErrorMessage = (error: unknown): string => {
  if (error instanceof ApiError) {
    try {
      // Пытаемся распарсить как JSON (формат gRPC-Gateway обычно { "message": "...", "code": ... })
      const errorData = JSON.parse(error.message);
      const message = errorData.message || errorData.error;

      if (message) {
        // Маппинг типичных ошибок бэкенда на русский
        if (message.includes("already exists")) return "Пользователь с таким именем уже зарегистрирован";
        if (message.includes("invalid password")) return "Неверный пароль";
        if (message.includes("not found")) return "Пользователь не найден";
        if (message.includes("too short")) return "Пароль слишком короткий";
        
        return message; // Если нет маппинга, возвращаем как есть
      }
    } catch {
      // Если это не JSON, возвращаем текст ошибки как есть
      if (error.status === 401) return "Неверное имя пользователя или пароль";
      if (error.status === 409) return "Это имя пользователя уже занято";
      if (error.status === 400) return "Ошибка в данных запроса";
      return error.message || "Ошибка сервера";
    }
  }

  if (error instanceof Error) return error.message;
  return "Произошла непредвиденная ошибка";
};
