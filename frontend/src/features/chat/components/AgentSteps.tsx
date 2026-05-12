import { clsx } from "clsx";
import type { StreamStep } from "../../../app/types";

const STEP_LABELS: Record<string, string> = {
  TOOL_NAME_RAG_SEARCH:     "Ищу в базе знаний",
  TOOL_NAME_WB_NEWS:        "Читаю новости WB",
  TOOL_NAME_ANALYTICS:      "Считаю аналитику",
  TOOL_NAME_PRODUCT_SEARCH: "Ищу товары",
  TOOL_NAME_UNSPECIFIED:    "Думаю",
  "Анализ запроса":         "Анализ запроса",
};

const labelStep = (text: string) => {
  const base = text.replace(/:\s*(готово|ошибка)$/, "").trim();
  return STEP_LABELS[base] ?? base;
};

const MAX_VISIBLE = 3;

interface AgentStepsProps {
  steps: StreamStep[];
  isStreaming: boolean;
}

export function AgentSteps({ steps, isStreaming }: AgentStepsProps) {
  if (steps.length === 0) return null;

  const startIdx = Math.max(0, steps.length - MAX_VISIBLE);

  return (
    <div className="flex flex-wrap items-center gap-x-[6px] gap-y-[4px]">
      {steps.map((step, i) => {
        const isVisible = i >= startIdx;
        const isNewest = i === steps.length - 1 && !step.done && isStreaming;

        return (
          <span
            key={`${i}-${step.text}`}
            className={clsx("inline-flex items-center gap-[6px]", isNewest && "view-enter")}
            style={{
              maxWidth: isVisible ? "300px" : 0,
              opacity: isVisible ? 1 : 0,
              overflow: "hidden",
              transition: "opacity 0.2s ease-out, max-width 0.25s ease-out",
            }}
          >
            {isVisible && i > startIdx && (
              <span className="text-[11px] text-[#d1d5db]">›</span>
            )}
            {step.done || !isStreaming ? (
              <span className="inline-flex items-center gap-[3px] text-[11px] text-[#9ca3af]">
                <span className="text-[#16a34a] text-[10px]">✓</span>
                {labelStep(step.text)}
              </span>
            ) : (
              <span className="inline-flex items-center gap-[4px] bg-[#fdf4fc] border border-[#f3c8ee] text-[#9d1f88] text-[11px] px-2 py-0.5 rounded-full">
                <span
                  className="animate-spin-step"
                  style={{
                    display: "inline-block",
                    width: 8,
                    height: 8,
                    borderRadius: "50%",
                    border: "1.5px solid #f3c8ee",
                    borderTopColor: "#9d1f88",
                    flexShrink: 0,
                  }}
                />
                {labelStep(step.text)}
              </span>
            )}
          </span>
        );
      })}
    </div>
  );
}
