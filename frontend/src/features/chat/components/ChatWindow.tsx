import React, { useEffect, useRef } from "react";
import { useChatStore } from "../../../app/strore";
import { MessageBubble } from "./MessageBubble";
import { ChatInput } from "./ChatInput";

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
          <div className="flex justify-center items-center h-full text-gray-400 animate-pulse">
            Загрузка истории...
          </div>
        ) : messages.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-full text-gray-400 space-y-2">
            <p>Чат пуст.</p>
            <p className="text-sm">Напишите "Привет", чтобы начать!</p>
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
