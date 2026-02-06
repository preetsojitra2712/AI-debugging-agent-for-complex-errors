"use client";

import { useState, useRef } from "react";
import { Terminal, Send, RotateCcw, Cpu } from "lucide-react";
import StepIndicator from "@/components/StepIndicator";
import ResultPanel from "@/components/ResultPanel";
import { streamDebug, type DebugResult, type ProgressEvent } from "@/lib/api";

const EXAMPLE_ERROR = `nvcc fatal   : Value 'sm_90a' is not defined for option 'gpu-architecture'
/usr/local/cuda-11.8/bin/nvcc -gencode arch=compute_90a,code=sm_90a -o main main.cu
make: *** [Makefile:12: main] Error 1`;

export default function Home() {
  const [errorLog, setErrorLog] = useState("");
  const [context, setContext] = useState("");
  const [isRunning, setIsRunning] = useState(false);
  const [currentStep, setCurrentStep] = useState("");
  const [stepDetail, setStepDetail] = useState("");
  const [completedSteps, setCompletedSteps] = useState<string[]>([]);
  const [result, setResult] = useState<DebugResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const resultRef = useRef<HTMLDivElement>(null);

  const handleSubmit = async () => {
    if (!errorLog.trim() || isRunning) return;

    setIsRunning(true);
    setResult(null);
    setError(null);
    setCurrentStep("");
    setStepDetail("");
    setCompletedSteps([]);

    try {
      const debugResult = await streamDebug(
        errorLog,
        context || null,
        (event: ProgressEvent) => {
          setCurrentStep((prev) => {
            if (prev && prev !== event.step) {
              setCompletedSteps((c) => [...c, prev]);
            }
            return event.step;
          });
          setStepDetail(event.detail);
        }
      );

      setCompletedSteps((c) => [...c, "formatting"]);
      setCurrentStep("done");
      setResult(debugResult);

      // Scroll to result
      setTimeout(() => {
        resultRef.current?.scrollIntoView({ behavior: "smooth" });
      }, 200);
    } catch (err) {
      setError(err instanceof Error ? err.message : "An unknown error occurred");
    } finally {
      setIsRunning(false);
    }
  };

  const handleReset = () => {
    setErrorLog("");
    setContext("");
    setResult(null);
    setError(null);
    setCurrentStep("");
    setStepDetail("");
    setCompletedSteps([]);
  };

  return (
    <main className="min-h-screen flex flex-col">
      {/* ── Header ─────────────────────────────────────────────────── */}
      <header className="border-b border-terminal-border bg-terminal-surface/50 backdrop-blur-sm sticky top-0 z-10">
        <div className="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-terminal-green/10 rounded-lg">
              <Cpu className="w-6 h-6 text-terminal-green" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-white tracking-tight">
                Systems Optimization Copilot
              </h1>
              <p className="text-xs text-terminal-muted">
                CUDA &middot; C++ &middot; Linker &middot; Build Errors
              </p>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-terminal-muted">
            <span className="flex items-center gap-1">
              <span className="w-2 h-2 rounded-full bg-terminal-green animate-pulse-slow" />
              Powered by You.com
            </span>
          </div>
        </div>
      </header>

      {/* ── Body ───────────────────────────────────────────────────── */}
      <div className="flex-1 max-w-5xl mx-auto w-full px-4 py-8 space-y-6">
        {/* Error Log Input */}
        <section className="glow-border rounded-xl border border-terminal-border bg-terminal-surface overflow-hidden">
          <div className="flex items-center gap-2 px-4 py-2.5 border-b border-terminal-border bg-terminal-bg/50">
            <Terminal className="w-4 h-4 text-terminal-green" />
            <span className="text-sm text-terminal-muted font-medium">
              Paste your error log
            </span>
            <div className="ml-auto flex gap-1.5">
              <span className="w-3 h-3 rounded-full bg-terminal-red/60" />
              <span className="w-3 h-3 rounded-full bg-terminal-amber/60" />
              <span className="w-3 h-3 rounded-full bg-terminal-green/60" />
            </div>
          </div>
          <textarea
            value={errorLog}
            onChange={(e) => setErrorLog(e.target.value)}
            placeholder="$ nvcc fatal : Value 'sm_90a' is not defined for option 'gpu-architecture'..."
            rows={8}
            className="w-full bg-transparent px-4 py-3 text-sm text-gray-200 placeholder-terminal-muted/50 resize-none focus:outline-none font-mono leading-relaxed"
          />
        </section>

        {/* Context (optional) */}
        <details className="group">
          <summary className="text-sm text-terminal-muted cursor-pointer hover:text-gray-300 transition-colors">
            + Optional context (OS, toolchain version, build command)
          </summary>
          <textarea
            value={context}
            onChange={(e) => setContext(e.target.value)}
            placeholder="e.g. Ubuntu 22.04, CUDA 11.8, GCC 12, building with cmake ..."
            rows={3}
            className="mt-2 w-full bg-terminal-surface border border-terminal-border rounded-lg px-4 py-3 text-sm text-gray-200 placeholder-terminal-muted/50 resize-none focus:outline-none focus:border-terminal-green/40 font-mono"
          />
        </details>

        {/* Actions */}
        <div className="flex items-center gap-3">
          <button
            onClick={handleSubmit}
            disabled={!errorLog.trim() || isRunning}
            className="flex items-center gap-2 px-5 py-2.5 bg-terminal-green text-terminal-bg font-semibold text-sm rounded-lg hover:bg-terminal-green/90 disabled:opacity-40 disabled:cursor-not-allowed transition-all"
          >
            <Send className="w-4 h-4" />
            {isRunning ? "Debugging…" : "Debug"}
          </button>
          <button
            onClick={() => setErrorLog(EXAMPLE_ERROR)}
            disabled={isRunning}
            className="px-4 py-2.5 text-sm text-terminal-muted border border-terminal-border rounded-lg hover:border-terminal-green/40 hover:text-gray-300 disabled:opacity-40 transition-all"
          >
            Try Example
          </button>
          {result && (
            <button
              onClick={handleReset}
              className="flex items-center gap-1.5 px-4 py-2.5 text-sm text-terminal-muted border border-terminal-border rounded-lg hover:border-terminal-red/40 hover:text-terminal-red transition-all"
            >
              <RotateCcw className="w-3.5 h-3.5" />
              Reset
            </button>
          )}
        </div>

        {/* Progress Indicator */}
        {isRunning && currentStep && (
          <section className="bg-terminal-surface border border-terminal-border rounded-xl p-4">
            <p className="text-xs text-terminal-muted mb-3 uppercase tracking-wider font-semibold">
              Agent Thinking…
            </p>
            <StepIndicator
              currentStep={currentStep}
              detail={stepDetail}
              completedSteps={completedSteps}
            />
          </section>
        )}

        {/* Error */}
        {error && (
          <div className="bg-terminal-red/10 border border-terminal-red/30 rounded-xl p-4 text-sm text-terminal-red">
            <strong>Error:</strong> {error}
          </div>
        )}

        {/* Result */}
        <div ref={resultRef}>
          {result && <ResultPanel result={result} />}
        </div>
      </div>

      {/* ── Footer ─────────────────────────────────────────────────── */}
      <footer className="border-t border-terminal-border py-4 text-center text-xs text-terminal-muted">
        Built for the You.com Hackathon &middot; Feb 2025
      </footer>
    </main>
  );
}
