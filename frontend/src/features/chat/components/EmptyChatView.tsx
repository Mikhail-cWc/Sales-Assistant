import React, { useState } from "react";
import { SendHorizontal } from "lucide-react";
import { useChatStore } from "../../../app/store";
import { ActionCards } from "./ActionCards";

export const EmptyChatView: React.FC = () => {
  const [input, setInput] = useState("");
  const { createChat, sendMessage, isSending } = useChatStore();

  const handleSend = async () => {
    if (!input.trim() || isSending) return;
    const text = input;
    setInput("");
    await createChat();
    await sendMessage(text);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="flex-1 flex flex-col justify-center bg-[#fafafa] overflow-hidden view-enter">
      <div className="flex flex-col items-center w-full px-4" style={{ paddingTop: 20, paddingBottom: 32 }}>

        {/* Action cards carousel */}
        <p className="text-[10.5px] font-semibold tracking-[0.08em] text-[#b0b8c4] uppercase mb-[12px]">
          Попробуйте спросить
        </p>
        <ActionCards />

        <div className="h-[20px]" />

        {/* Input */}
        <div className="w-full max-w-[680px]">
          <div className="bg-white border-[1.5px] border-[#e5e7eb] rounded-[14px] p-[10px_12px] flex items-end gap-2 focus-within:border-[#cb11ab] focus-within:shadow-[0_0_0_3px_rgba(203,17,171,0.08)] transition-all">
            <textarea
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="Спросите что-нибудь..."
              rows={1}
              className="flex-1 bg-transparent border-none resize-none outline-none text-[13px] text-gray-800 placeholder:text-gray-400 max-h-32"
              style={{ minHeight: "36px" }}
            />
            <button
              onClick={handleSend}
              disabled={!input.trim() || isSending}
              className="w-8 h-8 rounded-[8px] bg-gradient-to-br from-[#cb11ab] to-[#481173] text-white flex items-center justify-center disabled:opacity-30 flex-shrink-0 self-end transition-opacity"
            >
              <SendHorizontal size={15} />
            </button>
          </div>
          <p className="text-[11px] text-[#b0b8c4] text-center mt-[8px]">
            AI может допускать ошибки — проверяйте важные данные
          </p>
        </div>
      </div>
    </div>
  );
};
