import { Sidebar } from "./features/sidebar/components/Sidebar";
import { ChatWindow } from "./features/chat/components/ChatWindow";
import { useChatStore } from "./app/strore";

function App() {
  const { currentChatId } = useChatStore();

  return (
    <div className="flex h-screen w-screen bg-white overflow-hidden text-gray-900 font-sans">
      {/* Сайдбар */}
      <Sidebar />

      {/* Основная область */}
      <main className="flex-1 flex flex-col relative h-full">
        {currentChatId ? (
          <ChatWindow />
        ) : (
          // Заглушка, если чат не выбран
          <div className="flex-1 flex flex-col items-center justify-center bg-gray-50 text-center p-4">
            <div className="bg-white p-6 rounded-2xl shadow-sm border border-gray-100 max-w-md">
              <h1 className="text-2xl font-bold text-gray-800 mb-2">
                AI Assistant
              </h1>
              <p className="text-gray-500 mb-4">
                Ваш персональный помощник готов к работе.
              </p>
              <p className="text-sm text-blue-600 bg-blue-50 py-2 px-4 rounded-lg inline-block">
                Выберите чат слева или создайте новый
              </p>
            </div>
          </div>
        )}
      </main>
    </div>
  );
}

export default App;
