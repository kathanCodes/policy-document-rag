"use client";

import { motion, AnimatePresence } from "framer-motion";
import { useEffect, useRef, useState } from "react";

interface StatCardProps {
  value: number;
  label: string;
  index: number;
}

function AnimatedCounter({ value }: { value: number }) {
  const [display, setDisplay] = useState(0);
  const prevValue = useRef(0);

  useEffect(() => {
    const start = prevValue.current;
    const end = value;
    const duration = 800;
    const startTime = performance.now();

    const animate = (now: number) => {
      const elapsed = now - startTime;
      const progress = Math.min(elapsed / duration, 1);
      // Ease out cubic
      const eased = 1 - Math.pow(1 - progress, 3);
      setDisplay(Math.round(start + (end - start) * eased));

      if (progress < 1) {
        requestAnimationFrame(animate);
      }
    };

    requestAnimationFrame(animate);
    prevValue.current = end;
  }, [value]);

  return <>{display}</>;
}

export default function StatCard({ value, label, index }: StatCardProps) {
  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ duration: 0.5, delay: 0.1 * index, ease: "easeOut" }}
      whileHover={{
        y: -3,
        borderColor: "rgba(108, 99, 255, 0.35)",
        boxShadow: "0 8px 30px rgba(108, 99, 255, 0.12)",
      }}
      className="rounded-2xl p-5 text-center border border-border transition-all cursor-default"
      style={{
        background: "linear-gradient(145deg, rgba(26,29,41,0.8), rgba(14,17,23,0.9))",
      }}
    >
      <div className="gradient-text-sm text-3xl font-bold">
        <AnimatePresence mode="wait">
          <motion.span
            key={value}
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            transition={{ duration: 0.3 }}
          >
            <AnimatedCounter value={value} />
          </motion.span>
        </AnimatePresence>
      </div>
      <div className="text-[0.72rem] text-text-dim uppercase tracking-wider mt-1.5 font-medium">
        {label}
      </div>
    </motion.div>
  );
}
