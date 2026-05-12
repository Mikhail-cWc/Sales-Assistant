import React from "react";

interface AuthLayoutProps {
  children: React.ReactNode;
  title: string;
  subtitle?: string;
}

export const AuthLayout: React.FC<AuthLayoutProps> = ({
  children,
  title,
  subtitle,
}) => {
  return (
    <div className="min-h-screen w-screen flex items-center justify-center bg-gradient-to-br from-[#cb11ab]/10 via-white to-[#481173]/10">
      <div className="w-full max-w-md p-8">
        {/* Карточка авторизации */}
        <div className="bg-white rounded-2xl shadow-xl p-8 border border-gray-100">
          {/* Заголовок */}
          <div className="text-center mb-8">
            <h1 className="text-3xl font-bold bg-gradient-to-r from-[#cb11ab] to-[#481173] bg-clip-text text-transparent">
              {title}
            </h1>
            {subtitle && (
              <p className="text-gray-500 mt-2 text-sm">{subtitle}</p>
            )}
          </div>

          {/* Контент */}
          {children}
        </div>

        {/* Копирайт */}
        <p className="text-center text-gray-400 text-xs mt-6">
          Sales Assistant © {new Date().getFullYear()}
        </p>
      </div>
    </div>
  );
};
