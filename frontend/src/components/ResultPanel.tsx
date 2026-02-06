"use client";

import ReactMarkdown from "react-markdown";
import { ExternalLink } from "lucide-react";
import type { DebugResult } from "@/lib/api";

interface ResultPanelProps {
  result: DebugResult;
}

export default function ResultPanel({ result }: ResultPanelProps) {
  return (
    <div className="space-y-6 animate-in fade-in duration-500">
      {/* Analysis */}
      <section>
        <h2 className="flex items-center gap-2 text-terminal-green font-semibold text-lg mb-3">
          <span className="text-terminal-muted">$</span> Root-Cause Analysis
        </h2>
        <div className="bg-terminal-surface border border-terminal-border rounded-lg p-5 prose-terminal prose prose-sm prose-invert max-w-none">
          <ReactMarkdown>{result.analysis}</ReactMarkdown>
        </div>
      </section>

      {/* Solution */}
      <section>
        <h2 className="flex items-center gap-2 text-terminal-cyan font-semibold text-lg mb-3">
          <span className="text-terminal-muted">$</span> Step-by-Step Fix
        </h2>
        <div className="bg-terminal-surface border border-terminal-border rounded-lg p-5 prose-terminal prose prose-sm prose-invert max-w-none">
          <ReactMarkdown>{result.solution}</ReactMarkdown>
        </div>
      </section>

      {/* Sources */}
      {result.sources.length > 0 && (
        <section>
          <h2 className="flex items-center gap-2 text-terminal-amber font-semibold text-lg mb-3">
            <span className="text-terminal-muted">$</span> Sources
          </h2>
          <div className="space-y-2">
            {result.sources.map((source, idx) => (
              <a
                key={idx}
                href={source.url}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-start gap-3 bg-terminal-surface border border-terminal-border rounded-lg p-3 hover:border-terminal-green/40 transition-colors group"
              >
                <ExternalLink className="w-4 h-4 text-terminal-muted mt-0.5 shrink-0 group-hover:text-terminal-green" />
                <div className="min-w-0">
                  <p className="text-sm font-medium text-gray-200 group-hover:text-terminal-green truncate">
                    {source.title}
                  </p>
                  {source.snippet && (
                    <p className="text-xs text-terminal-muted mt-1 line-clamp-2">
                      {source.snippet}
                    </p>
                  )}
                </div>
              </a>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
