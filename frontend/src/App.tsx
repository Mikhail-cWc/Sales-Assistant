import { Sidebar } from "./features/sidebar/components/Sidebar";
import { ChatWindow } from "./features/chat/components/ChatWindow";
import { EmptyChatView } from "./features/chat/components/EmptyChatView";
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
          <EmptyChatView />
        )}
      </main>
    </div>
  );
}

export default App;
