import React, { useRef, useLayoutEffect, useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { clsx } from "clsx";
import type { Message } from "../../../app/types";
import { AgentSteps } from "./AgentSteps";
import { SourcesToggle } from "./SourcesToggle";
import { MessageActions } from "./MessageActions";

interface MessageBubbleProps {
  message: Message;
}

export const MessageBubble: React.FC<MessageBubbleProps> = ({ message }) => {
  const { role, content, isStreaming, isError, steps = [], sources = [] } = message;
  const [isHovered, setIsHovered] = useState(false);

  const prevContentRef = useRef('');
  const animKeyRef = useRef(0);

  // Читаем значения, зафиксированные после последнего коммита
  const prevContent = prevContentRef.current;
  const newChunk = isStreaming ? content.slice(prevContent.length) : '';

  // Обновляем рефы ПОСЛЕ коммита, чтобы Strict Mode double-render не мешал
  useLayoutEffect(() => {
    if (isStreaming) {
      if (content !== prevContentRef.current) {
        prevContentRef.current = content;
        animKeyRef.current += 1;
      }
    } else {
      prevContentRef.current = '';
    }
  }, [content, isStreaming]);

  if (role === "user") {
    return (
      <div className="flex justify-end w-full">
        <div className="bg-[#f5edf9] rounded-[14px_14px_3px_14px] px-[14px] py-[9px] max-w-[68%] text-[14px] leading-[1.6] text-gray-900 whitespace-pre-wrap break-words">
          {content}
        </div>
      </div>
    );
  }

  return (
    <div
      className="flex w-full"
      onMouseEnter={() => setIsHovered(true)}
      onMouseLeave={() => setIsHovered(false)}
    >
      <div className="flex flex-col gap-[6px] flex-1 min-w-0 max-w-[680px]">
        {steps.length > 0 && <AgentSteps steps={steps} isStreaming={!!isStreaming} />}

        {/* Typing indicator */}
        {isStreaming && (!content || content.trim() === "") && (
          <div className="flex gap-[5px] h-6 items-center">
            <span
              className="w-2 h-2 rounded-full animate-bounce"
              style={{ backgroundColor: "#cb11ab", animationDelay: "-0.3s", opacity: 0.7 }}
            />
            <span
              className="w-2 h-2 rounded-full animate-bounce"
              style={{ backgroundColor: "#cb11ab", animationDelay: "-0.15s", opacity: 0.7 }}
            />
            <span
              className="w-2 h-2 rounded-full animate-bounce"
              style={{ backgroundColor: "#cb11ab", opacity: 0.7 }}
            />
          </div>
        )}

        {content && (
          <div
            style={{ fontSize: "14px" }}
            className={clsx(
              "prose prose-sm max-w-none text-gray-800 break-words",
              "prose-p:mt-0 prose-p:mb-[10px] prose-p:leading-relaxed last:prose-p:mb-0",
              "prose-headings:mt-3 prose-headings:mb-1",
              "prose-li:my-0.5",
              "prose-code:before:content-none prose-code:after:content-none",
              "prose-table:text-[12px] prose-th:bg-gray-50 prose-th:font-semibold",
              isStreaming && "after:content-['▋'] after:ml-0.5 after:text-[#cb11ab] after:text-[0.7em] after:animate-pulse after:align-middle",
            )}
          >
            {isStreaming ? (
              <p className="m-0 whitespace-pre-wrap leading-relaxed">
                {prevContent}
                {newChunk && (
                  <span key={animKeyRef.current} className="stream-chunk-new">
                    {newChunk}
                  </span>
                )}
              </p>
            ) : (
              <ReactMarkdown
                remarkPlugins={[remarkGfm]}
                components={{
                  code({ className, children, ...props }) {
                    const isBlock = className?.includes("language-");
                    return isBlock ? (
                      <pre className="bg-gray-100 rounded-md p-3 overflow-x-auto text-[12px] my-2">
                        <code className={clsx("font-mono", className)} {...props}>{children}</code>
                      </pre>
                    ) : (
                      <code className="bg-gray-100 rounded px-1 py-0.5 text-[12px] font-mono" {...props}>
                        {children}
                      </code>
                    );
                  },
                  table({ children }) {
                    return (
                      <div className="overflow-x-auto my-2">
                        <table className="min-w-full border-collapse border border-gray-200 text-[12px]">{children}</table>
                      </div>
                    );
                  },
                  th({ children }) {
                    return <th className="border border-gray-200 px-3 py-1.5 text-left bg-gray-50">{children}</th>;
                  },
                  td({ children }) {
                    return <td className="border border-gray-200 px-3 py-1.5">{children}</td>;
                  },
                }}
              >
                {content}
              </ReactMarkdown>
            )}
          </div>
        )}

        {sources.length > 0 && <SourcesToggle sources={sources} />}

        {isError && (
          <div className="flex items-center gap-2 text-[12px] text-red-500 bg-red-50 rounded-lg px-3 py-2">
            <span>⚠</span>
            <span>Ошибка. Попробуйте ещё раз.</span>
          </div>
        )}

        {!isStreaming && (
          <MessageActions
            messageId={message.id}
            reaction={message.reaction}
            content={content}
            visible={isHovered}
          />
        )}
      </div>
    </div>
  );
};
