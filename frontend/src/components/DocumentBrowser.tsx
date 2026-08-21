"use client";

import { motion } from "framer-motion";

interface DocumentBrowserProps {
  documents: string[];
}

export default function DocumentBrowser({ documents }: DocumentBrowserProps) {
  return (
    <div className="flex flex-col gap-2 w-full h-full p-5 glass rounded-2xl md:rounded-[24px]">
      <h3 className="text-xs font-bold text-text-muted uppercase tracking-widest mb-3 flex items-center gap-2">
        <span className="w-2 h-2 rounded-full bg-primary/80" />
        Available Documents
      </h3>
      {documents.length === 0 ? (
        <div className="flex-1 flex flex-col items-center justify-center opacity-60 py-6">
          <span className="text-2xl mb-2">📁</span>
          <p className="text-sm text-text-dim text-center">No documents uploaded yet.</p>
        </div>
      ) : (
        <ul className="space-y-2 overflow-y-auto custom-scrollbar pr-1 flex-1">
          {documents.map((doc, idx) => (
            <motion.li
              key={idx}
              initial={{ opacity: 0, x: -10 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ delay: idx * 0.05, ease: "easeOut" }}
              className="flex items-center gap-3 p-3 rounded-xl bg-surface/30 border border-border/50 hover:bg-surface hover:border-primary/40 transition-all cursor-pointer group"
            >
              <div className="w-8 h-8 shrink-0 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center text-primary group-hover:scale-110 group-hover:bg-primary/20 transition-all">
                📄
              </div>
              <span className="text-sm text-foreground truncate font-medium group-hover:text-primary-100 transition-colors">
                {doc}
              </span>
            </motion.li>
          ))}
        </ul>
      )}
    </div>
  );
}
