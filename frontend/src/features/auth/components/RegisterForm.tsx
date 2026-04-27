import React, { useState } from "react";
import { useChatStore } from "../../../app/store";
import { AuthLayout } from "./AuthLayout";
import { getAuthErrorMessage } from "../utils/authErrors";

interface RegisterFormProps {
  onSwitchToLogin: () => void;
}

export const RegisterForm: React.FC<RegisterFormProps> = ({
  onSwitchToLogin,
}) => {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState<string | null>(null);

  const { register, isLoadingAuth } = useChatStore();

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    console.log('[REGISTER FORM] Submit triggered');

    if (!username || !password) {
      setError("Заполните все поля");
      return;
    }

    if (password.length < 6) {
      setError("Пароль должен быть не менее 6 символов");
      return;
    }

    if (password !== confirmPassword) {
      setError("Пароли не совпадают");
      return;
    }

    try {
      console.log('[REGISTER FORM] Calling register...');
      await register({ username, password });
      console.log('[REGISTER FORM] Register completed');
    } catch (err) {
      console.error('[REGISTER FORM] Register error:', err);
      setError(getAuthErrorMessage(err));
    }
  };

  return (
    <AuthLayout
      title="Регистрация"
      subtitle="Создайте аккаунт для начала работы"
    >
      <form onSubmit={handleSubmit} className="space-y-5">
        {/* Поле username */}
        <div>
          <label
            htmlFor="username"
            className="block text-sm font-medium text-gray-700 mb-1"
          >
            Имя пользователя
          </label>
          <input
            id="username"
            type="text"
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#cb11ab] focus:border-transparent transition-all outline-none text-gray-900 placeholder-gray-400"
            placeholder="Придумайте имя пользователя"
            disabled={isLoadingAuth}
          />
        </div>

        {/* Поле password */}
        <div>
          <label
            htmlFor="password"
            className="block text-sm font-medium text-gray-700 mb-1"
          >
            Пароль
          </label>
          <input
            id="password"
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#cb11ab] focus:border-transparent transition-all outline-none text-gray-900 placeholder-gray-400"
            placeholder="Придумайте пароль"
            disabled={isLoadingAuth}
          />
        </div>

        {/* Поле confirmPassword */}
        <div>
          <label
            htmlFor="confirmPassword"
            className="block text-sm font-medium text-gray-700 mb-1"
          >
            Подтвердите пароль
          </label>
          <input
            id="confirmPassword"
            type="password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            className="w-full px-4 py-2.5 border border-gray-300 rounded-lg focus:ring-2 focus:ring-[#cb11ab] focus:border-transparent transition-all outline-none text-gray-900 placeholder-gray-400"
            placeholder="Повторите пароль"
            disabled={isLoadingAuth}
          />
        </div>

        {/* Сообщение об ошибке */}
        {error && (
          <div className="bg-red-50 border border-red-200 text-red-600 px-4 py-2.5 rounded-lg text-sm">
            {error}
          </div>
        )}

        {/* Кнопка регистрации */}
        <button
          type="submit"
          disabled={isLoadingAuth}
          className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-[#cb11ab] to-[#481173] hover:opacity-90 text-white py-3 px-4 rounded-lg font-medium transition-all shadow-md disabled:opacity-50 disabled:cursor-not-allowed"
        >
          {isLoadingAuth ? (
            <>
              <div className="w-5 h-5 border-2 border-white/30 border-t-white rounded-full animate-spin" />
              Регистрация...
            </>
          ) : (
            "Зарегистрироваться"
          )}
        </button>

        {/* Переключатель на вход */}
        <p className="text-center text-sm text-gray-500">
          Уже есть аккаунт?{" "}
          <button
            type="button"
            onClick={onSwitchToLogin}
            className="text-[#cb11ab] hover:underline font-medium"
          >
            Войти
          </button>
        </p>
      </form>
    </AuthLayout>
  );
};
