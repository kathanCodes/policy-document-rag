"use client";

import { motion } from "framer-motion";
import { useRef, useEffect } from "react";

interface SearchBarProps {
  value: string;
  onChange: (val: string) => void;
  onSubmit: (e: React.FormEvent) => void;
  isAsking: boolean;
}

export default function SearchBar({ value, onChange, onSubmit, isAsking }: SearchBarProps) {
  const inputRef = useRef<HTMLInputElement>(null);

  // auto focus
  useEffect(() => {
    inputRef.current?.focus();
  }, []);

  return (
    <form onSubmit={onSubmit} className="relative w-full mx-auto z-30">
      <motion.div
        whileHover={{ scale: 1.005 }}
        whileTap={{ scale: 0.995 }}
        transition={{ duration: 0.2 }}
        className="relative group"
      >
        <div className="absolute inset-0 bg-primary/20 rounded-2xl md:rounded-[20px] blur-xl group-hover:bg-primary/30 transition-colors duration-500 -z-10" />
        <div className="glass rounded-2xl md:rounded-[20px] flex items-center p-2 border border-border/60 shadow-lg group-hover:border-primary/50 transition-colors bg-background/60 backdrop-blur-3xl">
          <span className="pl-4 text-primary text-lg">🔍</span>
          <input
            ref={inputRef}
            type="text"
            value={value}
            onChange={(e) => onChange(e.target.value)}
            placeholder="Ask a question or search your documents..."
            disabled={isAsking}
            className="flex-1 bg-transparent border-none px-4 py-3 md:py-4 text-sm md:text-base text-foreground placeholder:text-text-dim focus:outline-none focus:ring-0 disabled:opacity-50"
          />
          <button
            type="submit"
            disabled={!value.trim() || isAsking}
            className="px-6 py-3 rounded-[14px] text-sm font-semibold text-white bg-primary disabled:opacity-40 hover:bg-primary-dark transition-colors shadow-md flex items-center justify-center min-w-[100px]"
          >
            {isAsking ? (
              <span className="pulse-dot" />
            ) : (
              "Search"
            )}
          </button>
        </div>
      </motion.div>
    </form>
  );
}
