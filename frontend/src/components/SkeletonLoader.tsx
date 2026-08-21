"use client";

import { motion } from "framer-motion";

export default function SkeletonLoader() {
  return (
    <motion.div
      initial={{ opacity: 0, x: -20 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -20 }}
      className="mr-[10%] my-3 p-5 px-6 rounded-[18px_18px_18px_4px] border border-border"
      style={{ background: "rgba(26, 29, 41, 0.8)" }}
    >
      {/* AI Header Skeleton */}
      <div className="flex items-center gap-2 mb-4">
        <span className="pulse-dot" />
        <div className="skeleton h-3 w-36 rounded" />
      </div>

      {/* Answer Lines */}
      <div className="space-y-3">
        <div className="skeleton h-3.5 w-full rounded" />
        <div className="skeleton h-3.5 w-[92%] rounded" />
        <div className="skeleton h-3.5 w-[78%] rounded" />
        <div className="skeleton h-3.5 w-[85%] rounded" />
      </div>

      {/* Source Skeleton */}
      <div className="mt-5 space-y-2">
        <div className="skeleton h-16 w-full rounded-xl" />
        <div className="skeleton h-16 w-full rounded-xl" />
      </div>
    </motion.div>
  );
}
