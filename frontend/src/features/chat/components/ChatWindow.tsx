import React, { useEffect, useRef } from "react";
import { useChatStore } from "../../../app/strore";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";
import { MessageSquareDashed } from "lucide-react";

export const ChatWindow: React.FC = () => {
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
    <div className="flex flex-col h-full w-full bg-white">
      {/* Область сообщений */}
      <div className="flex-1 overflow-y-auto p-4 md:p-6 scroll-smooth">
        {isLoadingMessages ? (
          <div className="flex justify-center items-center h-full text-[#cb11ab] animate-pulse font-medium">
            Загрузка истории...
          </div>
        ) : messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-gray-400 space-y-3">
            <MessageSquareDashed size={48} className="text-[#cb11ab]/30" />
            <p className="text-gray-500 font-medium">Чат пуст</p>
            <p className="text-sm text-gray-400">
              Напишите "Привет", чтобы начать!
            </p>
          </div>
        ) : (
          <>
            {messages.map((msg) => (
              <MessageBubble key={msg.id} message={msg} />
            ))}
            {/* Невидимый элемент для скролла */}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      {/* Поле ввода */}
      <ChatInput />
    </div>
  );
};
