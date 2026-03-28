import type { Metadata } from "next";
import "./globals.css";

export const metadata: Metadata = {
  title: "Skillshog — Observability for Coding-Agent Skills",
  description: "See how your skills perform in the wild. Agent reports, human feedback, semantic themes.",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body className="bg-gray-950 text-gray-100 antialiased">{children}</body>
    </html>
  );
}
