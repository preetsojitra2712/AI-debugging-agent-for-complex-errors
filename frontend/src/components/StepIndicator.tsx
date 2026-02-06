"use client";

import { Search, FileText, Brain, CheckCircle2, Loader2, Terminal, Filter } from "lucide-react";

const STEP_CONFIG: Record<string, { icon: React.ElementType; label: string; color: string }> = {
  parsing:      { icon: Terminal,     label: "Parsing error log",    color: "text-terminal-cyan" },
  searching:    { icon: Search,       label: "Searching the web",    color: "text-terminal-amber" },
  filtering:    { icon: Filter,       label: "Filtering results",    color: "text-terminal-amber" },
  reading_docs: { icon: FileText,     label: "Reading documentation", color: "text-blue-400" },
  reasoning:    { icon: Brain,        label: "Reasoning solution",   color: "text-purple-400" },
  formatting:   { icon: CheckCircle2, label: "Formatting output",    color: "text-terminal-green" },
  done:         { icon: CheckCircle2, label: "Done",                 color: "text-terminal-green" },
};

const STEP_ORDER = ["parsing", "searching", "filtering", "reading_docs", "reasoning", "formatting", "done"];

interface StepIndicatorProps {
  currentStep: string;
  detail: string;
  completedSteps: string[];
}

export default function StepIndicator({ currentStep, detail, completedSteps }: StepIndicatorProps) {
  return (
    <div className="space-y-2">
      {STEP_ORDER.filter((s) => s !== "done").map((stepKey) => {
        const config = STEP_CONFIG[stepKey];
        const Icon = config.icon;
        const isCompleted = completedSteps.includes(stepKey);
        const isActive = currentStep === stepKey;

        return (
          <div
            key={stepKey}
            className={`flex items-center gap-3 px-3 py-2 rounded-lg transition-all duration-300 ${
              isActive
                ? "bg-terminal-surface border border-terminal-border"
                : isCompleted
                ? "opacity-60"
                : "opacity-25"
            }`}
          >
            {isActive ? (
              <Loader2 className={`w-4 h-4 ${config.color} animate-spin`} />
            ) : isCompleted ? (
              <CheckCircle2 className="w-4 h-4 text-terminal-green" />
            ) : (
              <Icon className="w-4 h-4 text-terminal-muted" />
            )}

            <span
              className={`text-sm ${
                isActive ? config.color + " font-medium" : isCompleted ? "text-terminal-green" : "text-terminal-muted"
              }`}
            >
              {config.label}
            </span>

            {isActive && detail && (
              <span className="text-xs text-terminal-muted ml-auto max-w-[200px] truncate">
                {detail}
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
}
