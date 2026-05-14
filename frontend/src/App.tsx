import { useState, useEffect, useRef } from "react";
import { Sidebar } from "./features/sidebar/components/Sidebar";
import { ChatWindow } from "./features/chat/components/ChatWindow";
import { EmptyChatView } from "./features/chat/components/EmptyChatView";
import { LoginForm } from "./features/auth/components/LoginForm";
import { RegisterForm } from "./features/auth/components/RegisterForm";
import { useAuth } from "./features/auth/hooks/useAuth";
import { useChatStore } from "./app/store";

const NARROW_THRESHOLD = 480;

function App() {
  const { isAuthenticated, isLoadingAuth } = useAuth();
  const { currentChatId } = useChatStore();
  const [isLoginView, setIsLoginView] = useState(true);
  const [isSidebarOpen, setIsSidebarOpen] = useState(true);
  const containerRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!isAuthenticated && !isLoadingAuth) {
      setIsLoginView(true);
    }
  }, [isAuthenticated, isLoadingAuth]);

  // Закрываем сайдбар при выборе чата на узкой панели
  useEffect(() => {
    if (currentChatId && containerRef.current) {
      if (containerRef.current.offsetWidth < NARROW_THRESHOLD) {
        setIsSidebarOpen(false);
      }
    }
  }, [currentChatId]);

  // При возврате на главную (без чата) — всегда открываем сайдбар
  useEffect(() => {
    if (!currentChatId) {
      setIsSidebarOpen(true);
    }
  }, [currentChatId]);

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

  if (!isAuthenticated) {
    return isLoginView ? (
      <LoginForm onSwitchToRegister={() => setIsLoginView(false)} />
    ) : (
      <RegisterForm onSwitchToLogin={() => setIsLoginView(true)} />
    );
  }

  return (
    <div
      ref={containerRef}
      className="flex h-screen w-screen bg-white overflow-hidden text-gray-900 font-sans"
    >
      {/* Сайдбар */}
      {isSidebarOpen && (
        <Sidebar onClose={() => setIsSidebarOpen(false)} />
      )}

      {/* Основная область */}
      <main className="flex-1 flex flex-col h-full overflow-hidden min-w-0">
        {currentChatId ? (
          <div key="chat" className="flex-1 flex flex-col h-full view-enter">
            <ChatWindow
              onOpenSidebar={isSidebarOpen ? undefined : () => setIsSidebarOpen(true)}
            />
          </div>
        ) : (
          <div key="empty" className="flex-1 flex flex-col h-full">
            <EmptyChatView />
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
