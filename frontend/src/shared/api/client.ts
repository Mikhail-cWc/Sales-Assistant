// src/shared/api/client.ts

const BASE_URL = "http://158.160.195.18";

export class ApiError extends Error {
  // ИСПРАВЛЕНИЕ: Убрали слово public. Просто объявляем тип.
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

export const apiClient = {
  async get<T>(endpoint: string, params?: Record<string, string>): Promise<T> {
    const url = new URL(`${BASE_URL}${endpoint}`);
    if (params) {
      Object.entries(params).forEach(([key, value]) =>
        url.searchParams.append(key, value),
      );
    }

    const response = await fetch(url.toString());

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  },

  // ИСПРАВЛЕНИЕ: Используем unknown вместо any
  async post<T>(endpoint: string, body: unknown): Promise<T> {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }

    return response.json();
  },

  async delete(endpoint: string): Promise<void> {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "DELETE",
    });

    if (!response.ok) {
      throw new ApiError(response.status, await response.text());
    }
  },

  async *streamChat(endpoint: string, body: unknown) {
    const response = await fetch(`${BASE_URL}${endpoint}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    if (!response.ok || !response.body) {
      throw new ApiError(response.status || 500, "Stream Error");
    }

    const reader = response.body.getReader();
    const decoder = new TextDecoder();
    let buffer = "";

    while (true) {
      const { done, value } = await reader.read();
      if (done) break;

      const chunk = decoder.decode(value, { stream: true });
      buffer += chunk;

      let boundary = buffer.indexOf("}");
      while (boundary !== -1) {
        const potentialJson = buffer.slice(0, boundary + 1);
        try {
          const start = potentialJson.indexOf("{");
          if (start !== -1) {
            const jsonStr = potentialJson.slice(start);
            const data = JSON.parse(jsonStr);
            yield data;
            buffer = buffer.slice(boundary + 1);
            boundary = buffer.indexOf("}");
          } else {
            buffer = buffer.slice(boundary + 1);
            boundary = buffer.indexOf("}");
          }
        } catch {
          // ИСПРАВЛЕНИЕ: Убрали переменную (e)
          boundary = buffer.indexOf("}", boundary + 1);
        }
      }
    }
  },
};
