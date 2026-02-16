import React from "react";
import { Trash2, MessageSquare } from "lucide-react";
import { clsx } from "clsx";
import type { ChatPreview } from "../../../app/types";

interface SidebarItemProps {
  chat: ChatPreview;
  isActive: boolean;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
}

export const SidebarItem: React.FC<SidebarItemProps> = ({
  chat,
  isActive,
  onSelect,
  onDelete,
}) => {
  return (
    <div
      onClick={() => onSelect(chat.dialogId)}
      className={clsx(
        "group flex items-center gap-3 p-3 rounded-lg cursor-pointer transition-colors",
        isActive
          ? "bg-[#cb11ab]/10 text-[#481173]" // Светло-фиолетовый фон
          : "text-gray-700 hover:bg-gray-100",
      )}
    >
      <MessageSquare
        size={18}
        className={clsx(
          "shrink-0",
          isActive ? "text-[#cb11ab]" : "text-gray-400", // Иконка Wildberries
        )}
      />

      <div className="flex-1 min-w-0">
        <p className="text-sm font-medium truncate">
          {chat.title || "Новый чат"}
        </p>
      </div>

      <button
        onClick={(e) => {
          e.stopPropagation();
          if (confirm("Удалить этот чат?")) {
            onDelete(chat.dialogId);
          }
        }}
        className={clsx(
          "p-1.5 rounded-md opacity-0 group-hover:opacity-100 transition-opacity",
          "hover:bg-red-100 hover:text-red-600 text-gray-400",
        )}
      >
        <Trash2 size={14} />
      </button>
    </div>
  );
};
