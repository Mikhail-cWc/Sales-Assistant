import React, { useEffect, useRef } from "react";
import { useChatStore } from "../../../app/store";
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
    <div className="flex flex-col h-full w-full bg-[#fafafa]">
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

      <ChatInput />
    </div>
  );
};
