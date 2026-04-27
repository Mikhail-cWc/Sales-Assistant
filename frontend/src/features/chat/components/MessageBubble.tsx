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
  const isStreaming = message.isStreaming;

  const formatTime = (timestamp?: number) => {
    if (!timestamp) return "";
    return new Date(timestamp).toLocaleTimeString([], {
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  return (
    <div
      className={clsx(
        "flex w-full mb-4",
        isUser ? "justify-end" : "justify-start",
      )}
    >
      <div
        className={clsx(
          "flex max-w-[85%] md:max-w-[75%] gap-2",
          isUser ? "flex-row-reverse" : "flex-row",
        )}
      >
        {/* Аватарка */}
        <div
          className={clsx(
            "w-8 h-8 rounded-full flex items-center justify-center shrink-0 self-end",
            isUser ? "bg-[#481173] text-white" : "bg-gray-200 text-gray-600",
            isError && "bg-red-100 text-red-600",
          )}
        >
          {isUser ? <User size={16} /> : <Bot size={16} />}
        </div>

        {/* Пузырь сообщения */}
        <div
          className={clsx(
            "px-3 py-2 rounded-2xl text-sm shadow-sm min-w-[80px] transition-all",
            isUser
              ? "bg-[#cb11ab] text-white rounded-tr-sm"
              : "bg-white border border-gray-200 text-gray-800 rounded-tl-sm",
            isError && "border-red-200 bg-red-50 text-red-800",
          )}
        >
          <div className="flex flex-col gap-1">
            {/* Состояние 1: Полная тишина от бэка (ждем первый байт) */}
            {isStreaming &&
            (!message.content || message.content.trim() === "") ? (
              <div className="flex gap-1 h-5 items-center px-1">
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.3s]"></span>
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce [animation-delay:-0.15s]"></span>
                <span className="w-1.5 h-1.5 bg-gray-400 rounded-full animate-bounce"></span>
              </div>
            ) : (
              <div
                className={clsx(
                  "prose prose-sm max-w-none break-words dark:prose-invert prose-p:m-0 prose-p:leading-snug",
                  // Добавляем мигающий курсор в конце, пока идет загрузка
                  message.isStreaming &&
                    "after:content-['●'] after:ml-1 after:text-[#cb11ab] after:animate-pulse",
                )}
              >
                <ReactMarkdown>{message.content}</ReactMarkdown>
              </div>
            )}

            {/* Время */}
            <div className="flex justify-end">
              <span
                className={clsx(
                  "text-[10px] leading-none pt-1",
                  isUser ? "text-purple-200" : "text-gray-400",
                )}
              >
                {formatTime(message.timestamp)}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
};
