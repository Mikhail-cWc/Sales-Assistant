import React from "react";
import ReactMarkdown from "react-markdown";
import { clsx } from "clsx";
import { User, Bot } from "lucide-react";
import type { Message } from "../../../app/types";

interface MessageBubbleProps {
  message: Message;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const isUser = message.role === "user";
  const isError = message.isError;

  return (
    <div
      className={clsx(
        "flex w-full mb-6",
        isUser ? "justify-end" : "justify-start",
      )}
    >
      <div
        className={clsx(
          "flex max-w-[85%] md:max-w-[75%] gap-3",
          isUser ? "flex-row-reverse" : "flex-row",
        )}
      >
        {/* Аватарка */}
        <div
          className={clsx(
            "w-8 h-8 rounded-full flex items-center justify-center shrink-0 mt-1",
            isUser ? "bg-[#481173] text-white" : "bg-gray-200 text-gray-600",
            isError && "bg-red-100 text-red-600",
          )}
        >
          {isUser ? <User size={16} /> : <Bot size={16} />}
        </div>

        {/* Текст сообщения */}
        <div
          className={clsx(
            "p-3 rounded-2xl text-sm leading-relaxed overflow-hidden",
            isUser
              ? "bg-[#cb11ab] text-white rounded-tr-sm" // Wildberries Primary
              : "bg-white border border-gray-200 text-gray-800 rounded-tl-sm shadow-sm",
            isError && "border-red-200 bg-red-50 text-red-800",
          )}
        >
          {/* Индикатор печати */}
          {message.isStreaming && !message.content ? (
            <div className="flex gap-1 h-5 items-center px-1">
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
              <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce"></span>
            </div>
          ) : (
            <div className="prose prose-sm max-w-none break-words dark:prose-invert">
              <ReactMarkdown>{message.content}</ReactMarkdown>
            </div>
          )}
        </div>
      </div>
    </div>
  );
};
