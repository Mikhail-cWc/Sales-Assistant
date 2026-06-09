import React, { useState, useEffect } from "react";
import { SendHorizontal } from "lucide-react";
import { useChatStore } from "../../../app/store";

export const ChatInput: React.FC = () => {
  const [input, setInput] = useState("");
  const { sendMessage, isSending, pendingInput, clearPendingInput } = useChatStore();

  useEffect(() => {
    if (pendingInput) {
      setInput(pendingInput);
      clearPendingInput();
    }
  }, [pendingInput, clearPendingInput]);

  const handleSend = async () => {
    if (!input.trim() || isSending) return;
    const text = input;
    setInput("");
    await sendMessage(text);
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  return (
    <div className="p-4 border-t border-gray-100 bg-[#fafafa]">
      <div className="bg-[#f9fafb] border-[1.5px] border-[#e5e7eb] rounded-[12px] p-[8px_10px] flex items-end gap-2 focus-within:border-[#cb11ab] transition-colors">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Напишите сообщение..."
          className="flex-1 bg-transparent border-none resize-none outline-none text-[13px] text-gray-800 placeholder:text-gray-400 max-h-32 min-h-[24px]"
          rows={1}
          style={{ height: "auto", minHeight: "36px" }}
        />
        <button
          onClick={handleSend}
          disabled={!input.trim() || isSending}
          className="w-8 h-8 rounded-[8px] bg-gradient-to-br from-[#cb11ab] to-[#481173] text-white flex items-center justify-center disabled:opacity-40 flex-shrink-0"
        >
          <SendHorizontal size={15} />
        </button>
      </div>
      <p className="text-[10px] text-[#d1d5db] text-center mt-[6px]">AI может допускать ошибки</p>
    </div>
  );
};
