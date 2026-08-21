"use client";

import { motion } from "framer-motion";
import type { Source } from "@/lib/api";

interface SourceCardProps {
  source: Source;
  index: number;
  onClick: () => void;
}

export default function SourceCard({ source, index, onClick }: SourceCardProps) {
  const similarityPct = Math.round(source.similarity * 100);

  return (
    <motion.div
      initial={{ opacity: 0, y: 8 }}
      animate={{ opacity: 1, y: 0 }}
      whileHover={{ scale: 1.02, y: -2 }}
      whileTap={{ scale: 0.98 }}
      transition={{ duration: 0.2, delay: 0.05 * index }}
      onClick={onClick}
      className="flex-1 min-w-[220px] rounded-2xl p-4 cursor-pointer border border-border transition-all hover:border-accent/40 hover:bg-surface shadow-sm group relative overflow-hidden"
      style={{ background: "rgba(20, 23, 33, 0.6)" }}
    >
      <div className="absolute top-0 right-0 w-24 h-24 bg-primary/5 rounded-full blur-2xl -mr-10 -mt-10 group-hover:bg-primary/10 transition-colors" />

      <div className="flex justify-between items-start mb-3 gap-2 relative z-10">
        <span className="text-[0.8rem] font-semibold text-accent truncate flex items-center gap-1.5">
          <span>📄</span>
          <span className="truncate">{source.source}</span>
        </span>
        <span className="text-[0.7rem] font-medium text-[#A8A3FF] bg-primary/10 px-2 py-0.5 rounded-md whitespace-nowrap group-hover:bg-primary/20 transition-colors border border-primary/10">
          {similarityPct}%
        </span>
      </div>
      
      <p className="text-[0.8rem] text-text-muted line-clamp-2 italic leading-relaxed relative z-10">
        "{source.preview}"
      </p>
      
      {/* Similarity Bar */}
      <div className="w-full bg-border/40 h-1 rounded-full mt-4 overflow-hidden relative z-10">
        <motion.div
          className="h-full bg-gradient-to-r from-primary to-[#4ECDC4] rounded-full"
          initial={{ width: 0 }}
          animate={{ width: `${similarityPct}%` }}
          transition={{ duration: 0.8, delay: 0.1 * index, ease: "easeOut" }}
        />
      </div>
    </motion.div>
  );
}
