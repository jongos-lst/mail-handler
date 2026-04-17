"use client";

import { motion } from "framer-motion";
import { Inbox, Sparkles, Table2 } from "lucide-react";

const STAGES = [
  { key: "gmail", label: "Gmail", sub: "unread", Icon: Inbox },
  { key: "llm", label: "LLM", sub: "classify + extract", Icon: Sparkles },
  { key: "sheet", label: "Sheet", sub: "append row", Icon: Table2 },
] as const;

export function PipelineDiagram() {
  return (
    <div className="relative rounded-xl border border-border bg-surface p-6 shadow-sm sm:p-10">
      <div
        className="pointer-events-none absolute inset-x-0 top-1/2 mx-auto h-px w-[85%] -translate-y-1/2 bg-border"
        aria-hidden
      />
      <motion.span
        aria-hidden
        className="pointer-events-none absolute top-1/2 h-2 w-2 -translate-y-1/2 rounded-full bg-primary shadow-[0_0_14px_rgba(0,113,227,0.6)]"
        initial={{ left: "10%" }}
        animate={{ left: ["10%", "50%", "90%", "10%"] }}
        transition={{ duration: 4, repeat: Infinity, ease: "linear", times: [0, 0.45, 0.9, 1] }}
      />

      <div className="relative grid grid-cols-3 gap-4 sm:gap-8">
        {STAGES.map(({ key, label, sub, Icon }, i) => (
          <motion.div
            key={key}
            initial={{ opacity: 0, y: 8 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: i * 0.15 }}
            className="flex flex-col items-center gap-3"
          >
            <div className="flex h-14 w-14 items-center justify-center rounded-full border border-border bg-bg text-fg shadow-sm sm:h-16 sm:w-16">
              <Icon className="h-5 w-5 sm:h-6 sm:w-6" strokeWidth={1.75} />
            </div>
            <div className="text-center">
              <div className="text-sm font-medium text-fg">{label}</div>
              <div className="text-xs text-fg-subtle">{sub}</div>
            </div>
          </motion.div>
        ))}
      </div>
    </div>
  );
}
