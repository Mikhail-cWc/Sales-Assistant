import { useChatStore } from "../../../app/store";

export function FollowUpBar() {
  const { followUpSuggestions, setPendingInput } = useChatStore();

  if (!followUpSuggestions.length) return null;

  return (
    <div className="px-4 py-2 bg-white border-t border-gray-100 flex items-center gap-2 flex-wrap">
      <span className="text-[10px] text-gray-400 whitespace-nowrap">Можно спросить:</span>
      {followUpSuggestions.map((s, i) => (
        <button
          key={i}
          onClick={() => setPendingInput(s)}
          className="text-[11px] bg-[#fdf4fc] border border-[#f3c8ee] text-[#9d1f88] px-[10px] py-[4px] rounded-full hover:bg-[#f3c8ee] transition-colors"
        >
          {s}
        </button>
      ))}
    </div>
  );
}
