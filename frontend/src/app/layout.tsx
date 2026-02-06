import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Systems Optimization Copilot",
  description:
    "AI-powered debugger for CUDA, C++, and linker errors — powered by You.com",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en" className="dark">
      <body className="min-h-screen">{children}</body>
    </html>
  );
}
