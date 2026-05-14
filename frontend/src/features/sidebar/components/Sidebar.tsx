import React, { useEffect } from "react";
import { Plus, LogOut, User, Bot, MessageSquare, ChevronLeft } from "lucide-react";
import { useChatStore } from "../../../app/store";
import { SidebarItem } from "./SidebarItem";

interface SidebarProps {
  onClose?: () => void;
}

export const Sidebar: React.FC<SidebarProps> = ({ onClose }) => {
  const {
    chats,
    currentChatId,
    isAuthenticated,
    isLoadingChats,
    loadChats,
    selectChat,
    goHome,
    deleteChat,
    logout,
    user,
  } = useChatStore();

  useEffect(() => {
    if (isAuthenticated) loadChats();
  }, [loadChats, isAuthenticated]);

  return (
    <aside className="w-64 h-full border-r border-gray-200 bg-white flex flex-col shrink-0">
      {/* Хедер */}
      <div className="p-4 border-b border-gray-100">
        <div className="flex items-center gap-[10px] mb-3">
          <div className="w-[30px] h-[30px] rounded-[8px] bg-gradient-to-br from-[#cb11ab] to-[#481173] flex items-center justify-center flex-shrink-0">
            <Bot size={15} className="text-white" />
          </div>
          <span className="text-[13px] font-semibold text-gray-800 flex-1">WB Ассистент</span>
          {onClose && (
            <button
              onClick={onClose}
              className="p-1 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-all"
              title="Скрыть список чатов"
            >
              <ChevronLeft size={16} />
            </button>
          )}
        </div>
        <button
          onClick={() => { goHome(); }}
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
              <div key={i} className="flex items-center gap-3 p-3 animate-pulse">
                <div className="w-5 h-5 bg-gray-200 rounded shrink-0" />
                <div className="h-4 bg-gray-200 rounded w-3/4" />
              </div>
            ))}
          </>
        )}

        {!isLoadingChats && chats.length === 0 && (
          <div className="flex flex-col items-center text-center py-10 px-4 gap-[6px]">
            <MessageSquare size={28} className="text-gray-200 mb-1" />
            <p className="text-[12px] font-medium text-gray-400">Чатов пока нет</p>
            <p className="text-[11px] text-gray-300">Задайте первый вопрос</p>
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

      {/* Футер */}
      <div className="p-3 border-t border-gray-100">
        <div className="flex items-center gap-3 p-2 rounded-lg bg-gray-50">
          <div className="w-8 h-8 bg-gradient-to-br from-[#cb11ab] to-[#481173] rounded-full flex items-center justify-center">
            <User size={14} className="text-white" />
          </div>
          <div className="flex-1 min-w-0">
            <p className="text-sm font-medium text-gray-900 truncate capitalize">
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
