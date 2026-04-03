import { config } from "../config";
import type { LoginCredentials, RegisterCredentials, AuthResponse } from "../../app/types";

const BASE_URL = config.API_URL;
const AUTH_BASE = "/v1/user";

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
  const headers: Record<string, string> = {};
  const token = getToken();
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  return headers;
};

export const authApi = {
  /**
   * Вход пользователя
   * gRPC-Gateway принимает параметры через query string
   */
  async login(credentials: LoginCredentials): Promise<AuthResponse> {
    const params = new URLSearchParams({
      username: credentials.username,
      password: credentials.password,
    });

    const response = await fetch(`${BASE_URL}${AUTH_BASE}/login?${params}`, {
      method: "POST",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Login failed: ${response.status} ${errorText}`);
    }

    return response.json();
  },

  /**
   * Регистрация пользователя
   */
  async register(credentials: RegisterCredentials): Promise<AuthResponse> {
    const params = new URLSearchParams({
      username: credentials.username,
      password: credentials.password,
    });

    const response = await fetch(`${BASE_URL}${AUTH_BASE}/register?${params}`, {
      method: "POST",
      headers: getAuthHeaders(),
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Register failed: ${response.status} ${errorText}`);
    }

    return response.json();
  },
};
