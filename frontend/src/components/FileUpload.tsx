"use client";

import { motion } from "framer-motion";
import { useCallback, useState, useRef } from "react";

interface FileUploadProps {
  onUpload: (file: File) => void;
  isUploading: boolean;
  uploadedFile: string | null;
}

export default function FileUpload({
  onUpload,
  isUploading,
  uploadedFile,
}: FileUploadProps) {
  const [dragOver, setDragOver] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault();
      setDragOver(false);
      const file = e.dataTransfer.files[0];
      if (file) onUpload(file);
    },
    [onUpload]
  );

  const handleFileChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      const file = e.target.files?.[0];
      if (file) onUpload(file);
    },
    [onUpload]
  );

  return (
    <div>
      <motion.div
        onDragOver={(e) => {
          e.preventDefault();
          setDragOver(true);
        }}
        onDragLeave={() => setDragOver(false)}
        onDrop={handleDrop}
        onClick={() => fileInputRef.current?.click()}
        className={`upload-zone p-6 text-center cursor-pointer ${
          dragOver ? "drag-over" : ""
        }`}
        whileHover={{ scale: 1.01 }}
        whileTap={{ scale: 0.99 }}
      >
        <input
          ref={fileInputRef}
          type="file"
          accept=".pdf,.docx,.txt"
          onChange={handleFileChange}
          className="hidden"
        />

        {isUploading ? (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            className="flex flex-col items-center gap-2"
          >
            <motion.div
              animate={{ rotate: 360 }}
              transition={{ repeat: Infinity, duration: 1.2, ease: "linear" }}
              className="w-6 h-6 border-2 border-primary/30 border-t-primary rounded-full"
            />
            <span className="text-xs text-text-muted">
              Processing document...
            </span>
          </motion.div>
        ) : uploadedFile ? (
          <motion.div
            initial={{ scale: 0.9, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            className="flex flex-col items-center gap-1.5"
          >
            <span className="text-2xl">✅</span>
            <span className="text-xs text-accent font-medium truncate max-w-full">
              {uploadedFile}
            </span>
            <span className="text-[0.65rem] text-text-dim">
              Click or drag to replace
            </span>
          </motion.div>
        ) : (
          <div className="flex flex-col items-center gap-1.5">
            <span className="text-2xl opacity-60">📄</span>
            <span className="text-xs text-text-muted">
              Drop a file or <span className="text-primary font-medium">browse</span>
            </span>
            <span className="text-[0.65rem] text-text-dim">
              PDF, DOCX, TXT
            </span>
          </div>
        )}
      </motion.div>
    </div>
  );
}
