"use client";

import { motion, AnimatePresence } from "framer-motion";
import type { Source } from "@/lib/api";
import { useEffect } from "react";

interface ChunkViewerProps {
  source: Source | null;
  onClose: () => void;
}

export default function ChunkViewer({ source, onClose }: ChunkViewerProps) {
  // Prevent body scroll when open
  useEffect(() => {
    if (source) {
      document.body.style.overflow = "hidden";
    } else {
      document.body.style.overflow = "";
    }
    return () => {
      document.body.style.overflow = "";
    };
  }, [source]);

  return (
    <AnimatePresence>
      {source && (
        <>
          {/* Backdrop */}
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/60 backdrop-blur-md z-50 transition-all"
          />
          
          {/* Modal */}
          <div className="fixed inset-0 flex items-center justify-center z-[60] p-4 sm:p-6 pointer-events-none">
            <motion.div
              initial={{ opacity: 0, scale: 0.95, y: 20 }}
              animate={{ opacity: 1, scale: 1, y: 0 }}
              exit={{ opacity: 0, scale: 0.95, y: 20 }}
              transition={{ type: "spring", damping: 25, stiffness: 300 }}
              className="pointer-events-auto w-full max-w-2xl glass bg-[rgba(15,15,22,0.85)] rounded-3xl overflow-hidden shadow-[0_0_50px_rgba(108,99,255,0.15)] flex flex-col max-h-[85vh] border border-border/80"
            >
              {/* Header */}
              <div className="flex items-center justify-between px-6 py-4 border-b border-border/60 bg-surface/30">
                <div className="flex items-center gap-4">
                  <div className="w-10 h-10 rounded-xl bg-primary/20 flex items-center justify-center text-primary text-lg border border-primary/20">
                    📄
                  </div>
                  <div>
                    <h3 className="font-semibold text-foreground text-sm sm:text-base truncate max-w-[200px] sm:max-w-[300px]">
                      {source.source}
                    </h3>
                    <p className="text-xs sm:text-sm text-text-muted mt-0.5 flex items-center gap-2">
                      <span>Chunk {source.chunk_index ?? "—"}</span>
                      <span className="w-1 h-1 rounded-full bg-border" />
                      <span className="text-[#A8A3FF] font-medium">{Math.round(source.similarity * 100)}% Match</span>
                    </p>
                  </div>
                </div>
                <button
                  onClick={onClose}
                  className="w-8 h-8 flex items-center justify-center rounded-full hover:bg-white/10 transition-colors text-text-muted hover:text-foreground focus:outline-none"
                >
                  ✕
                </button>
              </div>

              {/* Content */}
              <div className="p-6 sm:p-8 overflow-y-auto custom-scrollbar flex-1 bg-gradient-to-b from-transparent to-black/20">
                <h4 className="text-[0.7rem] font-bold text-accent mb-4 uppercase tracking-widest flex items-center gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-accent" />
                  Extracted Content
                </h4>
                <div className="prose prose-invert max-w-none">
                  <p className="text-sm sm:text-base leading-[1.8] text-text-muted/90 font-light whitespace-pre-wrap">
                    {source.preview}
                  </p>
                </div>
              </div>

              {/* Footer */}
              <div className="px-6 py-4 border-t border-border/60 bg-surface/30 flex justify-end">
                <button
                  onClick={onClose}
                  className="px-6 py-2.5 rounded-[12px] text-sm font-medium bg-surface hover:bg-surface-hover border border-border transition-colors text-foreground hover:text-white"
                >
                  Close Viewer
                </button>
              </div>
            </motion.div>
          </div>
        </>
      )}
    </AnimatePresence>
  );
}
