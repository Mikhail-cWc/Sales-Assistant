import React, { useEffect } from "react";
import { Plus, LogOut, User } from "lucide-react";
import { useChatStore } from "../../../app/store";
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
    logout,
    user,
  } = useChatStore();

  useEffect(() => {
    loadChats();
  }, [loadChats]);

  return (
    <aside className="w-64 h-full border-r border-gray-200 bg-white flex flex-col">
      {/* Хедер с кнопкой нового чата */}
      <div className="p-4 border-b border-gray-100">
        <button
          onClick={() => createChat()}
          className="w-full flex items-center justify-center gap-2 bg-gradient-to-r from-[#cb11ab] to-[#481173] hover:opacity-90 text-white py-2 px-4 rounded-lg text-sm font-medium transition-all shadow-md"
        >
          <Plus size={16} />
          Новый чат
        </button>
      </div>

      {/* Список чатов */}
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

      {/* Футер с профилем и logout */}
      <div className="p-3 border-t border-gray-100">
        <div className="flex items-center gap-3 p-2 rounded-lg bg-gray-50">
          <div className="w-8 h-8 bg-gradient-to-br from-[#cb11ab] to-[#481173] rounded-full flex items-center justify-center">
            <User size={14} className="text-white" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate">
              {user?.username || "Пользователь"}
            </p>
          </div>
          <button
            onClick={logout}
            className="p-1.5 text-gray-400 hover:text-red-500 hover:bg-red-50 rounded-lg transition-all"
            title="Выйти"
          >
            <LogOut size={16} />
          </button>
        </div>
      </div>
    </aside>
  );
};
