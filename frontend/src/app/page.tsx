"use client";

import { useState, useRef, useEffect, useCallback } from "react";
import { motion, AnimatePresence } from "framer-motion";
import { api } from "@/lib/api";
import type { Source } from "@/lib/api";

import Hero from "@/components/Hero";
import StatCard from "@/components/StatCard";
import ChatMessage from "@/components/ChatMessage";
import SkeletonLoader from "@/components/SkeletonLoader";
import ExampleChips from "@/components/ExampleChips";
import FileUpload from "@/components/FileUpload";

import SearchBar from "@/components/SearchBar";
import DocumentBrowser from "@/components/DocumentBrowser";
import ChunkViewer from "@/components/ChunkViewer";

// ─── Types ───

interface Message {
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  chunksCount?: number;
}

// ─── Main Page ───

export default function Home() {
  // Document state
  const [uploadedFile, setUploadedFile] = useState<string | null>(null);
  const [isUploading, setIsUploading] = useState(false);
  const [totalChunks, setTotalChunks] = useState(0);
  const [docCount, setDocCount] = useState(0);
  const [isIndexed, setIsIndexed] = useState(false);
  const [documents, setDocuments] = useState<string[]>([]);

  // Chat state
  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [isAsking, setIsAsking] = useState(false);
  const [error, setError] = useState<string | null>(null);
  
  // UI state
  const [selectedSource, setSelectedSource] = useState<Source | null>(null);

  const chatEndRef = useRef<HTMLDivElement>(null);

  // ─── Auto-scroll on new messages ───
  useEffect(() => {
    chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, isAsking]);

  // ─── Check health on mount ───
  useEffect(() => {
    api.health()
      .then((h) => {
        if (h.document_indexed) {
          setIsIndexed(true);
          api.stats().then((s) => {
            setTotalChunks(s.total_chunks ?? 0);
            setDocCount(s.sources?.length ?? 0);
            if (s.sources) setDocuments(s.sources);
          });
        }
      })
      .catch(() => {
        // Backend not running — that's fine
      });
  }, []);

  // ─── Handlers ───

  const handleUpload = useCallback(async (file: File) => {
    setIsUploading(true);
    setError(null);
    try {
      const result = await api.upload(file);
      setUploadedFile(result.filename);
      setTotalChunks(result.chunks);
      
      setDocuments(prev => {
        if (!prev.includes(result.filename)) {
          const next = [...prev, result.filename];
          setDocCount(next.length);
          return next;
        }
        return prev;
      });
      
      setIsIndexed(true);
      setMessages([]); // Clear chat on new doc
    } catch (err: any) {
      setError(err.message || "Upload failed");
    } finally {
      setIsUploading(false);
    }
  }, []);

  const handleAsk = useCallback(
    async (q: string) => {
      const trimmed = q.trim();
      if (!trimmed || isAsking) return;

      setQuestion("");
      setError(null);

      // Add user message immediately
      setMessages((prev) => [...prev, { role: "user", content: trimmed }]);
      setIsAsking(true);

      try {
        const result = await api.ask(trimmed, 5); // Hardcoded topK=5
        setMessages((prev) => [
          ...prev,
          {
            role: "assistant",
            content: result.answer,
            sources: result.sources,
            chunksCount: result.retrieved_chunks,
          },
        ]);
      } catch (err: any) {
        setError(err.message || "Failed to get answer");
        // Remove the user message on error
        setMessages((prev) => prev.slice(0, -1));
      } finally {
        setIsAsking(false);
      }
    },
    [isAsking]
  );

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    handleAsk(question);
  };

  // ─── Render ───

  return (
    <div className="min-h-screen animated-bg relative overflow-hidden font-sans text-foreground">
      {/* ─── Starry Deep Space Background ─── */}
      <div className="stars" />
      
      {/* ─── Glowing Horizon Background ─── */}
      <div className="horizon-glow opacity-60" />
      <div className="horizon-line opacity-50" />

      {/* ─── Top Navigation ─── */}
      <header className="relative z-50 flex items-center justify-between px-6 py-5 max-w-[1400px] mx-auto w-full">
        <div className="flex items-center gap-3">
          <span className="text-2xl text-primary bg-primary/10 p-2 rounded-xl border border-primary/20">⚡</span>
          <span className="text-xl font-bold tracking-tight text-white bg-clip-text text-transparent bg-gradient-to-r from-white to-text-muted">DocuQuery</span>
        </div>
      </header>

      {/* ─── Main Content ─── */}
      <main className="relative z-10 flex flex-col pt-4 pb-12 px-4 md:px-6 h-[calc(100vh-90px)] max-w-[1400px] mx-auto w-full">
        
        {/* Error Banner */}
        <AnimatePresence>
          {error && (
            <motion.div
              initial={{ opacity: 0, y: -20 }}
              animate={{ opacity: 1, y: 0 }}
              exit={{ opacity: 0, y: -20 }}
              className="absolute top-2 left-1/2 -translate-x-1/2 z-50 p-4 rounded-xl border border-red-500/30 bg-red-500/10 backdrop-blur-md text-red-400 text-sm flex items-center gap-4 shadow-2xl"
            >
              <span>❌ {error}</span>
              <button
                onClick={() => setError(null)}
                className="text-red-400 hover:text-red-300 cursor-pointer p-1"
              >
                ✕
              </button>
            </motion.div>
          )}
        </AnimatePresence>

        {!isIndexed ? (
          /* ─── Upload State ─── */
          <div className="flex flex-col items-center justify-center flex-1 w-full max-w-2xl mx-auto h-full">
            <Hero />
            <motion.div 
              initial={{ opacity: 0, y: 30 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2, duration: 0.6 }}
              className="mt-12 w-full glass rounded-[32px] p-8 md:p-12 shadow-2xl border border-border/80 bg-background/40"
            >
              <FileUpload
                onUpload={handleUpload}
                isUploading={isUploading}
                uploadedFile={uploadedFile}
              />
              <p className="text-center text-xs text-text-dim mt-6 max-w-[250px] mx-auto leading-relaxed">
                Secure local processing. Your documents never leave this environment.
              </p>
            </motion.div>
          </div>
        ) : (
          /* ─── App Dashboard State ─── */
          <div className="flex flex-col lg:flex-row gap-6 h-full flex-1 w-full mt-4">
            
            {/* Left Sidebar - Document Browser */}
            <motion.div 
              initial={{ opacity: 0, x: -20 }}
              animate={{ opacity: 1, x: 0 }}
              className="w-full lg:w-72 xl:w-80 shrink-0 flex flex-col gap-4"
            >
              <div className="h-48 lg:h-auto lg:flex-1">
                <DocumentBrowser documents={documents} />
              </div>
              
              <div className="glass rounded-[24px] p-4 grid grid-cols-2 lg:flex lg:flex-col gap-3 border border-border/60 bg-surface/20">
                <StatCard value={totalChunks} label="Indexed Chunks" index={0} />
                <StatCard value={docCount} label="Active Documents" index={1} />
              </div>
            </motion.div>

            {/* Main Chat/Search Area */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex-1 flex flex-col h-full overflow-hidden max-h-full pb-4"
            >
              {/* Search Bar Component */}
              <div className="mb-4 w-full">
                <SearchBar 
                  value={question} 
                  onChange={setQuestion} 
                  onSubmit={handleSubmit} 
                  isAsking={isAsking} 
                />
              </div>

              {/* Chat Terminal / Results */}
              <div className="flex-1 glass rounded-[32px] overflow-hidden flex flex-col shadow-2xl relative border border-border/80 bg-[rgba(12,13,20,0.6)] backdrop-blur-2xl">
                
                {/* Terminal Header */}
                <div className="bg-black/40 px-6 py-4 border-b border-border/40 flex items-center gap-2 shrink-0 backdrop-blur-md">
                  <div className="flex gap-2">
                    <div className="w-3 h-3 rounded-full bg-red-500/80 shadow-[0_0_10px_rgba(239,68,68,0.5)]" />
                    <div className="w-3 h-3 rounded-full bg-yellow-500/80 shadow-[0_0_10px_rgba(234,179,8,0.5)]" />
                    <div className="w-3 h-3 rounded-full bg-green-500/80 shadow-[0_0_10px_rgba(34,197,94,0.5)]" />
                  </div>
                  <span className="ml-4 text-[0.65rem] text-text-dimmer font-bold tracking-[0.2em] uppercase">
                    DocuQuery Intelligence
                  </span>
                </div>

                {/* Messages Area */}
                <div className="flex-1 overflow-y-auto p-4 md:p-8 relative custom-scrollbar scroll-smooth">
                  <div className="flex flex-col min-h-full pb-8 max-w-4xl mx-auto w-full">
                    
                    {messages.length === 0 && !isAsking && (
                      <div className="m-auto w-full flex flex-col items-center justify-center opacity-80 pt-10">
                        <div className="text-center mb-8">
                          <h2 className="text-2xl font-bold text-white mb-2">How can I help you?</h2>
                          <p className="text-text-muted text-sm">Ask a question about your uploaded documents.</p>
                        </div>
                        <ExampleChips onSelect={handleAsk} disabled={isAsking} />
                      </div>
                    )}

                    {messages.map((msg, i) => (
                      <ChatMessage
                        key={i}
                        role={msg.role}
                        content={msg.content}
                        sources={msg.sources}
                        chunksCount={msg.chunksCount}
                        index={i}
                        onViewSource={(src) => setSelectedSource(src)}
                      />
                    ))}

                    <AnimatePresence>
                      {isAsking && <SkeletonLoader />}
                    </AnimatePresence>

                    <div ref={chatEndRef} className="h-4" />
                  </div>
                </div>
              </div>
            </motion.div>
          </div>
        )}
      </main>

      {/* ─── Chunk Viewer Modal ─── */}
      <ChunkViewer 
        source={selectedSource} 
        onClose={() => setSelectedSource(null)} 
      />
    </div>
  );
}
