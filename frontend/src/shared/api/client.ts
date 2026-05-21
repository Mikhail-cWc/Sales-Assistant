import { config } from "../config";

const BASE_URL = config.API_URL;

/**
 * Получение токена из localStorage
 */
const getToken = (): string | null => {
  if (typeof window === "undefined") return null;
  return localStorage.getItem("auth_token");
};

/**
 * Получение заголовков с токеном авторизации
 */
const getAuthHeaders = (): Record<string, string> => {
  const headers: Record<string, string> = { "Content-Type": "application/json" };
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
};


/**
 * Кастомный класс ошибки для обработки проблем с API
 */
export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}


/**
 * Базовый клиент для выполнения HTTP-запросов
 */
export const apiClient = {
  /**
   * Универсальный GET-запрос
   * @param endpoint - путь (например, '/v1/chat')
   * @param params - объект с query-параметрами
   */
  async get<T>(endpoint: string, params?: Record<string, string>): Promise<T> {
    const url = new URL(`${BASE_URL}${endpoint}`);
    if (params) {
      Object.entries(params).forEach(([key, value]) =>
        url.searchParams.append(key, value),
      );
    }

    const response = await fetch(url.toString(), {
      headers: getAuthHeaders(),
    });

    // Если статус не 2xx, выбрасываем нашу ApiError
    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  },

  /**
   * POST-запрос для отправки данных
   */
  async post<T>(endpoint: string, body: unknown, customHeaders?: Record<string, string>): Promise<T> {
    const headers = customHeaders ? { ...getAuthHeaders(), ...customHeaders } : getAuthHeaders();
    
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "POST",
      headers,
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  },

  /**
   * PUT-запрос для обновления ресурсов
   */
  async put<T>(endpoint: string, body: unknown): Promise<T> {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "PUT",
      headers: getAuthHeaders(),
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  },

  /**
   * DELETE-запрос для удаления ресурсов
   */
  async delete(endpoint: string): Promise<void> {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "DELETE",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }
  },

  /**
   * Потоковый метод для обработки ответов в реальном времени.
   * Позволяет получать данные по мере их генерации сервером.
   */
  async *streamChat(endpoint: string, body: unknown) {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "POST",
      headers: getAuthHeaders(),
      body: JSON.stringify(body),
    });

    if (!response.ok || !response.body) {
      throw new ApiError(response.status || 500, "Stream Error");
    }

    // Создаем поток для чтения данных
    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = ""; // Буфер для хранения недополученных частей JSON

    while (true) {
      const { done, value } = await reader.read();
      if (done) break; // Условие выхода из цикла

      buffer += decoder.decode(value, { stream: true });

      /**
       * Алгоритм поиска валидных JSON-объектов в потоке текста.
       * Ищем границы { ... }, учитывая вложенность.
       */
      let depth = 0;      // Глубина вложенности фигурных скобок
      let start = -1;     // Индекс начала JSON-объекта
      let lastValidIndex = -1;

      for (let i = 0; i < buffer.length; i++) {
        if (buffer[i] === "{") {
          if (depth === 0) start = i; // Начало корневого объекта
          depth++;
        } else if (buffer[i] === "}") {
          depth--;
          
          // Если глубина вернулась к 0, значит мы нашли закрывающую скобку корневого объекта
          if (depth === 0 && start !== -1) {
            const jsonStr = buffer.slice(start, i + 1);
            lastValidIndex = i;
            start = -1;

            try {
              // Превращаем строку в объект и отдаём его через yield
              const data = JSON.parse(jsonStr);
              if (Array.isArray(data)) {
                for (const item of data) {
                  yield item;
                }
              } else {
                yield data;
              }
            } catch (e) {
              console.log(e);
            }
          }
        }
      }

      // Очищаем буфер от обработанных объектов, оставляя только начало следующего
      if (lastValidIndex !== -1) {
        buffer = buffer.slice(lastValidIndex + 1);
      }
    }
  },
};
