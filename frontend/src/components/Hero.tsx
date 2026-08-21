"use client";

import { motion } from "framer-motion";
import type { Variants } from "framer-motion";

const container: Variants = {
  hidden: { opacity: 0 },
  show: {
    opacity: 1,
    transition: { staggerChildren: 0.15, delayChildren: 0.2 },
  },
};

const item: Variants = {
  hidden: { opacity: 0, y: 20 },
  show: { opacity: 1, y: 0, transition: { duration: 0.8, ease: "easeOut" as const } },
};

export default function Hero() {
  return (
    <motion.div
      variants={container}
      initial="hidden"
      animate="show"
      className="text-center pt-24 pb-12 relative z-10"
    >
      {/* Badge */}
      <motion.div variants={item}>
        <span className="inline-flex items-center gap-1.5 text-[0.75rem] font-medium tracking-wide px-3.5 py-1.5 rounded-full border border-primary/20 bg-surface/50 text-foreground backdrop-blur-md">
          <span className="text-primary">✨</span> New: AI integration just landed
        </span>
      </motion.div>

      {/* Title */}
      <motion.h1
        variants={item}
        className="text-5xl md:text-7xl font-semibold mt-6 mb-4 leading-tight tracking-tight text-white"
      >
        Think better with <br className="md:hidden" /> DocuQuery
      </motion.h1>

      {/* Subtitle */}
      <motion.p
        variants={item}
        className="text-text-muted text-base md:text-lg max-w-xl mx-auto leading-relaxed font-light"
      >
        Never miss a note, idea or connection. Upload your policy documents and get precise, source-backed answers.
      </motion.p>
    </motion.div>
  );
}
