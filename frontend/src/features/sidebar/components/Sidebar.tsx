import React, { useEffect } from "react";
import { Plus } from "lucide-react";
import { useChatStore } from "../../../app/strore";
import { SidebarItem } from "./SidebarItem";

export const Sidebar: React.FC = () => {
  const {
    chats,
    currentChatId,
    isLoadingChats,
    loadChats,
    selectChat,
    createChat,
    deleteChat,
  } = useChatStore();

  // ИСПРАВЛЕНИЕ: Добавили loadChats в массив зависимостей
  useEffect(() => {
    loadChats();
  }, [loadChats]);

  return (
    <aside className="w-64 h-full border-r border-gray-200 bg-white flex flex-col">
      <div className="p-4 border-b border-gray-100">
        <button
          onClick={() => createChat()}
          className="w-full flex items-center justify-center gap-2 bg-blue-600 hover:bg-blue-700 text-white py-2 px-4 rounded-lg text-sm font-medium transition-colors"
        >
          <Plus size={16} />
          Новый чат
        </button>
      </div>

      <div className="flex-1 overflow-y-auto p-2 space-y-1">
        {isLoadingChats && chats.length === 0 && (
          <>
            {[1, 2, 3].map((i) => (
              <div
                key={i}
                className="flex items-center gap-3 p-3 animate-pulse"
              >
                <div className="w-5 h-5 bg-gray-200 rounded shrink-0" />
                <div className="h-4 bg-gray-200 rounded w-3/4" />
              </div>
            ))}
          </>
        )}

        {!isLoadingChats && chats.length === 0 && (
          <div className="text-center text-gray-400 py-10 text-sm">
            Чатов пока нет
          </div>
        )}

        {chats.map((chat) => (
          <SidebarItem
            key={chat.dialogId}
            chat={chat}
            isActive={currentChatId === chat.dialogId}
            onSelect={selectChat}
            onDelete={deleteChat}
          />
        ))}
      </div>
    </aside>
  );
};
