"use client";

import { motion } from "framer-motion";
import type { Variants } from "framer-motion";

interface ExampleChipsProps {
  onSelect: (question: string) => void;
  disabled: boolean;
}

const EXAMPLES = [
  "What are the key terms and definitions?",
  "What exclusions or limitations apply?",
  "What is the claims process?",
];

const container: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.1, delayChildren: 0.3 },
  },
};

const chip: Variants = {
  hidden: { opacity: 0, y: 12, scale: 0.9 },
  show: {
    opacity: 1,
    y: 0,
    scale: 1,
    transition: { type: "spring" as const, stiffness: 300, damping: 20 },
  },
};

export default function ExampleChips({ onSelect, disabled }: ExampleChipsProps) {
  return (
    <div className="mt-6">
      <h3 className="text-lg font-semibold text-foreground mb-1">
        💬 Ask anything about your document
      </h3>
      <p className="text-sm text-text-dim mb-4">
        Type a question below or try one of these examples:
      </p>

      <motion.div
        variants={container}
        initial="hidden"
        animate="show"
        className="flex flex-wrap gap-3"
      >
        {EXAMPLES.map((q) => (
          <motion.button
            key={q}
            variants={chip}
            whileHover={{
              scale: 1.04,
              borderColor: "rgba(108, 99, 255, 0.4)",
              boxShadow: "0 4px 20px rgba(108, 99, 255, 0.15)",
            }}
            whileTap={{ scale: 0.97 }}
            onClick={() => onSelect(q)}
            disabled={disabled}
            className="px-4 py-2.5 rounded-xl text-sm text-text-muted border border-border bg-surface/60 hover:text-foreground transition-colors cursor-pointer disabled:opacity-40 disabled:cursor-not-allowed"
          >
            {q}
          </motion.button>
        ))}
      </motion.div>
    </div>
  );
}
