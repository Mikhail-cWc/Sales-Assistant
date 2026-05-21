import React from "react";
import { useChatStore } from "../../../app/store";

const ThumbUpIcon = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path
      d="M4.5 6.5L6.5 2C7.3 2 8.3 2.5 8.3 4V5.5H11.3C11.9 5.5 12.4 6.1 12.1 6.7L10.7 10.7C10.5 11.2 10 11.5 9.4 11.5H4.5V6.5Z"
      stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" strokeLinecap="round"
    />
    <path d="M4.5 6.5V11.5H2.5V6.5H4.5Z" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round"/>
  </svg>
);

const ThumbDownIcon = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path
      d="M4.5 7.5L6.5 12C7.3 12 8.3 11.5 8.3 10V8.5H11.3C11.9 8.5 12.4 7.9 12.1 7.3L10.7 3.3C10.5 2.8 10 2.5 9.4 2.5H4.5V7.5Z"
      stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round" strokeLinecap="round"
    />
    <path d="M4.5 7.5V2.5H2.5V7.5H4.5Z" stroke="currentColor" strokeWidth="1.3" strokeLinejoin="round"/>
  </svg>
);

const CopyIcon = () => (
  <svg width="14" height="14" viewBox="0 0 14 14" fill="none" xmlns="http://www.w3.org/2000/svg">
    <rect x="5.5" y="1.5" width="7" height="8" rx="1.2" stroke="currentColor" strokeWidth="1.3"/>
    <rect x="1.5" y="4.5" width="7" height="8" rx="1.2" stroke="currentColor" strokeWidth="1.3"/>
  </svg>
);

interface MessageActionsProps {
  messageId: string;
  reaction: "like" | "dislike" | null | undefined;
  content: string;
  visible: boolean;
}

export const MessageActions: React.FC<MessageActionsProps> = ({
  messageId,
  reaction,
  content,
  visible,
}) => {
  const setMessageReaction = useChatStore((s) => s.setMessageReaction);

  const handleReaction = (newReaction: "like" | "dislike") => {
    setMessageReaction(messageId, reaction === newReaction ? null : newReaction);
  };

  const handleCopy = () => {
    navigator.clipboard.writeText(content);
  };

  const opacity = visible ? 1 : reaction ? 0.35 : 0;

  return (
    <div
      className="flex gap-[2px] mt-[2px] transition-opacity duration-150"
      style={{
        opacity,
        background: "white",
        border: "1px solid #e5e7eb",
        borderRadius: "8px",
        padding: "2px",
        boxShadow: "0 1px 4px rgba(0,0,0,0.08)",
        display: "inline-flex",
        alignSelf: "flex-start",
      }}
    >
      <button
        onClick={() => handleReaction("like")}
        title="Полезно"
        className="flex items-center justify-center w-[26px] h-[26px] rounded-[6px] border-none cursor-pointer transition-colors duration-100 hover:bg-gray-100"
        style={{
          background: reaction === "like" ? "#f5edf9" : "transparent",
          color: reaction === "like" ? "#cb11ab" : "#9ca3af",
        }}
      >
        <ThumbUpIcon />
      </button>
      <button
        onClick={() => handleReaction("dislike")}
        title="Не полезно"
        className="flex items-center justify-center w-[26px] h-[26px] rounded-[6px] border-none cursor-pointer transition-colors duration-100 hover:bg-gray-100"
        style={{
          background: reaction === "dislike" ? "#fef2f2" : "transparent",
          color: reaction === "dislike" ? "#dc2626" : "#9ca3af",
        }}
      >
        <ThumbDownIcon />
      </button>
      <div className="w-[1px] bg-gray-200 self-stretch mx-[2px] my-[3px]" />
      <button
        onClick={handleCopy}
        title="Копировать"
        className="flex items-center justify-center w-[26px] h-[26px] rounded-[6px] border-none cursor-pointer transition-colors duration-100 hover:bg-gray-100"
        style={{ background: "transparent", color: "#9ca3af" }}
      >
        <CopyIcon />
      </button>
    </div>
  );
};
