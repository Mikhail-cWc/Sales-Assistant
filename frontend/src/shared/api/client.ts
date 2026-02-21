import { config } from "../config";

const BASE_URL = config.API_URL;

export class ApiError extends Error {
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

      buffer += decoder.decode(value, { stream: true });

      let depth = 0;
      let start = -1;
      let lastValidIndex = -1;

      for (let i = 0; i < buffer.length; i++) {
        if (buffer[i] === "{") {
          if (depth === 0) start = i;
          depth++;
        } else if (buffer[i] === "}") {
          depth--;
          if (depth === 0 && start !== -1) {
            const jsonStr = buffer.slice(start, i + 1);
            lastValidIndex = i;
            start = -1;

            try {
              const data = JSON.parse(jsonStr);
              yield data;
            } catch (e) {
              console.log(e);
            }
          }
        }
      }

      if (lastValidIndex !== -1) {
        buffer = buffer.slice(lastValidIndex + 1);
      }
    }
  },
};
