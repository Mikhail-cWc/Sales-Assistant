import { useState, useEffect } from "react";
import { Sidebar } from "./features/sidebar/components/Sidebar";
import { ChatWindow } from "./features/chat/components/ChatWindow";
import { EmptyChatView } from "./features/chat/components/EmptyChatView";
import { LoginForm } from "./features/auth/components/LoginForm";
import { RegisterForm } from "./features/auth/components/RegisterForm";
import { useAuth } from "./features/auth/hooks/useAuth";
import { useChatStore } from "./app/store";

function App() {
  const { isAuthenticated, isLoadingAuth } = useAuth();
  const { currentChatId } = useChatStore();
  const [isLoginView, setIsLoginView] = useState(true);

  console.log('[APP] Render:', { isAuthenticated, isLoadingAuth, currentChatId });

  // При логауте сбрасываем состояние на форму входа
  useEffect(() => {
    if (!isAuthenticated && !isLoadingAuth) {
      setIsLoginView(true);
    }
  }, [isAuthenticated, isLoadingAuth]);

  // Показываем спиннер во время проверки авторизации
  if (isLoadingAuth) {
    return (
      <div className="min-h-screen w-screen flex items-center justify-center bg-gradient-to-br from-[#cb11ab]/10 via-white to-[#481173]/10">
        <div className="text-center">
          <div className="w-12 h-12 border-4 border-[#cb11ab]/30 border-t-[#cb11ab] rounded-full animate-spin mx-auto mb-4" />
          <p className="text-gray-500 font-medium">Загрузка...</p>
        </div>
      </div>
    );
  }

  // Если не авторизован - показываем форму входа/регистрации
  if (!isAuthenticated) {
    console.log('[APP] Showing auth forms');
    return isLoginView ? (
      <LoginForm onSwitchToRegister={() => setIsLoginView(false)} />
    ) : (
      <RegisterForm onSwitchToLogin={() => setIsLoginView(true)} />
    );
  }

  // Если авторизован - показываем основной интерфейс
  console.log('[APP] Showing main app');
  return (
    <div className="flex h-screen w-screen bg-white overflow-hidden text-gray-900 font-sans">
      {/* Сайдбар */}
      <Sidebar />

      {/* Основная область */}
      <main className="flex-1 flex flex-col relative h-full">
        {currentChatId ? (
          <ChatWindow />
        ) : (
          <EmptyChatView />
        )}
      </main>
    </div>
  );
}

export default App;
