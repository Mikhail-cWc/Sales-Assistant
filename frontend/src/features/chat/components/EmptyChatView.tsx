import React, { useState } from "react";
import { SendHorizontal } from "lucide-react";
import { useChatStore } from "../../../app/strore";

const SUGGESTIONS = [
  { icon: "📦", text: "Где посмотреть поставки товаров?" },
  { icon: "📊", text: "Покажи мне аналитику по моим карточкам" },
  { icon: "⭐", text: "Как настроить автоответ на отзывы?" },
  { icon: "🔥", text: "Какие товары сейчас самые популярные?" },
];

export const EmptyChatView: React.FC = () => {
  const [input, setInput] = useState("");
  const [isStarting, setIsStarting] = useState(false);
  const { createChat, sendMessage } = useChatStore();

  const handleStartChat = async (text: string) => {
    if (!text.trim() || isStarting) return;
    
    setIsStarting(true);
    try {
      await createChat();
      await sendMessage(text);
    } finally {
      setIsStarting(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleStartChat(input);
    }
  };

  return (
    <div className="flex-1 flex flex-col items-center bg-gray-50 p-4 overflow-y-auto">
      <div className="flex-1 flex flex-col justify-center items-center w-full max-w-3xl mx-auto min-h-min py-8">
        
        {/* Main welcome block */}
        <div className="bg-white p-8 rounded-2xl shadow-sm border border-gray-100 max-w-xl w-full text-center mb-10">
          <h1 className="text-2xl font-bold text-gray-800 mb-3">
            AI Assistant
          </h1>
          <p className="text-gray-500 mb-5 text-sm">
            Ваш персональный помощник готов к работе.
          </p>
          <div className="bg-blue-50/60 text-blue-500 text-sm py-2 px-6 rounded-lg inline-block font-medium">
            Выберите чат слева или создайте новый
          </div>
        </div>

        {/* Suggestions Title */}
        <p className="text-sm text-gray-400 mb-4">Или выберите, что вас интересует:</p>

        {/* Suggestions Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 w-full mb-8 max-w-3xl">
          {SUGGESTIONS.map((s, idx) => (
             <button
              key={idx}
              onClick={() => handleStartChat(s.text)}
              disabled={isStarting}
              className="bg-white border border-gray-100 p-5 rounded-xl text-left hover:border-gray-300 hover:shadow-sm transition-all flex items-start gap-4 disabled:opacity-50 disabled:cursor-not-allowed group shadow-sm"
            >
              <span className="text-xl leading-tight">{s.icon}</span>
              <span className="text-sm text-gray-700 group-hover:text-gray-900 leading-snug">{s.text}</span>
            </button>
          ))}
        </div>
      </div>

      {/* Bottom Input Block */}
      <div className="w-full max-w-3xl mx-auto bg-white border border-gray-200 rounded-2xl p-2 flex items-end gap-2 focus-within:ring-2 focus-within:ring-[#cb11ab]/20 focus-within:border-[#cb11ab] transition-all shadow-sm">
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Напишите сообщение..."
          disabled={isStarting}
          className="flex-1 bg-transparent border-none resize-none focus:ring-0 text-sm max-h-32 min-h-[24px] py-3 px-4 outline-none text-gray-800 placeholder:text-gray-400 disabled:opacity-50"
          rows={1}
          style={{ height: "auto", minHeight: "44px" }}
        />
        <button
          onClick={() => handleStartChat(input)}
          disabled={!input.trim() || isStarting}
          className="p-2.5 rounded-xl bg-[#cb11ab] text-white hover:bg-[#481173] disabled:opacity-50 disabled:cursor-not-allowed transition-colors mb-0.5 shrink-0"
        >
          <SendHorizontal size={20} />
        </button>
      </div>
      
      {/* Footer Note */}
      <div className="text-center mt-4 mb-2 w-full max-w-3xl mx-auto">
        <p className="text-xs text-gray-400">
          AI может допускать ошибки. Проверяйте важную информацию.
        </p>
      </div>
    </div>
  );
};
