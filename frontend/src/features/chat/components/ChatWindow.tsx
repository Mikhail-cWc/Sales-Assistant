import React, { useEffect, useRef } from "react";
import { Menu } from "lucide-react";
import { useChatStore } from "../../../app/store";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { FollowUpBar } from "./FollowUpBar";

interface ChatWindowProps {
  onOpenSidebar?: () => void;
}

export const ChatWindow: React.FC<ChatWindowProps> = ({ onOpenSidebar }) => {
  const { messages, isLoadingMessages, currentChatId } = useChatStore();
  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages, currentChatId]);

  if (!currentChatId) return null;

  return (
    <div className="flex flex-col h-full w-full bg-[#fafafa]">
      {onOpenSidebar && (
        <div className="flex items-center gap-2 px-3 py-2 border-b border-gray-100 bg-white">
          <button
            onClick={onOpenSidebar}
            className="p-1.5 text-gray-500 hover:text-[#cb11ab] hover:bg-[#cb11ab]/10 rounded-lg transition-all"
            title="Список чатов"
          >
            <Menu size={18} />
          </button>
        </div>
      )}

      <div className="flex-1 overflow-y-auto scroll-smooth">
        {isLoadingMessages ? (
          <div className="flex justify-center items-center h-full text-[#cb11ab] animate-pulse font-medium">
            Загрузка истории...
          </div>
        ) : (
          <div className="flex flex-col gap-[18px] p-[20px_40px_12px]">
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            <div ref={messagesEndRef} />
          </div>
        )}
      </div>

      <FollowUpBar />
      <ChatInput />
    </div>
  );
};
