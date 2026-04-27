import { useEffect } from "react";
import { useChatStore } from "../../../app/store";

let hasCheckedAuth = false;

/**
 * Хук для управления авторизацией
 * Автоматически проверяет токен при загрузке приложения (только один раз)
 */
export const useAuth = () => {
  const { isAuthenticated, user, isLoadingAuth, checkAuth, logout } =
    useChatStore();

  // Проверяем токен только один раз при загрузке приложения
  useEffect(() => {
    console.log('[USEAUTH] useEffect, hasCheckedAuth:', hasCheckedAuth);
    if (!hasCheckedAuth) {
      hasCheckedAuth = true;
      console.log('[USEAUTH] Calling checkAuth()');
      checkAuth();
    }
  }, [checkAuth]);

  return {
    isAuthenticated,
    user,
    isLoadingAuth,
    logout,
  };
};
