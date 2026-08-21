import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "DocuQuery AI — Intelligent Document Q&A",
  description:
    "Upload any policy document and get precise, source-backed answers powered by AI retrieval-augmented generation. Free, fast, and private.",
  icons: { icon: "data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 100 100'><text y='.9em' font-size='90'>⚡</text></svg>" },
};

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode;
}>) {
  return (
    <html lang="en">
      <body className="antialiased">{children}</body>
    </html>
  );
}
