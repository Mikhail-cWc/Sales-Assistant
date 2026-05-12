import { useState } from "react";
import { ChevronRight } from "lucide-react";
import type { Source } from "../../../app/types";

interface SourcesToggleProps {
  sources: Source[];
}

export function SourcesToggle({ sources }: SourcesToggleProps) {
  const [open, setOpen] = useState(false);

  if (sources.length === 0) return null;

  return (
    <div className="mt-[4px]">
      <button
        onClick={() => setOpen((v) => !v)}
        className="inline-flex items-center gap-[4px] text-[11px] text-[#9ca3af] hover:text-[#cb11ab] transition-colors cursor-pointer"
      >
        <ChevronRight
          size={12}
          style={{
            transition: "transform 0.2s",
            transform: open ? "rotate(90deg)" : "rotate(0deg)",
          }}
        />
        Источники&nbsp;·&nbsp;{sources.length}
      </button>

      {open && (
        <div className="flex flex-wrap gap-[5px] mt-[6px]">
          {sources.map((src, i) => (
            <a
              key={i}
              href={src.url}
              target="_blank"
              rel="noopener noreferrer"
              className="inline-flex items-center gap-[4px] bg-[#fdf4fc] border border-[#f3c8ee] rounded-full px-[9px] py-[3px] text-[#cb11ab] text-[10.5px] hover:bg-[#f3c8ee] transition-colors"
            >
              {src.emoji && <span>{src.emoji}</span>}
              {src.label}
            </a>
          ))}
        </div>
      )}
    </div>
  );
}
