import React, { useState } from "react";
import { SendHorizontal } from "lucide-react";
import { useChatStore } from "../../../app/strore";

export const ChatInput: React.FC = () => {
  const [input, setInput] = useState("");
  const { sendMessage, isSending } = useChatStore();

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
    <div className="p-4 border-t border-gray-100 bg-white">
      <div className="flex items-end gap-2 bg-gray-50 border border-gray-200 rounded-xl p-2 focus-within:ring-2 focus-within:ring-[#cb11ab]/20 focus-within:border-[#cb11ab] transition-all">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Напишите сообщение..."
          className="flex-1 bg-transparent border-none resize-none focus:ring-0 text-sm max-h-32 min-h-[24px] py-2 px-2 outline-none text-gray-800 placeholder:text-gray-400"
          rows={1}
          style={{ height: "auto", minHeight: "40px" }}
        />

        <button
          onClick={handleSend}
          disabled={!input.trim() || isSending}
          className="p-2 rounded-lg bg-[#cb11ab] text-white hover:bg-[#481173] disabled:opacity-50 disabled:cursor-not-allowed transition-colors mb-0.5"
        >
          <SendHorizontal size={18} />
        </button>
      </div>
      <div className="text-center mt-2">
        <p className="text-xs text-gray-400">
          AI может допускать ошибки. Проверяйте важную информацию.
        </p>
      </div>
    </div>
  );
};
