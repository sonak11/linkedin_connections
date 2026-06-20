import type { Metadata } from "next";
import "./globals.css";
import { Sidebar } from "@/components/ui/Sidebar";
import { Providers } from "@/components/ui/Providers";
import { Toaster } from "sonner";

export const metadata: Metadata = {
  title: "Recruiting Agent — Summer 2027",
  description: "Internship recruiting automation for Sonakshi Sharma",
};

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  return (
    <html lang="en">
      <body>
        <Providers>
          <div className="flex h-screen overflow-hidden">
            <Sidebar />
            <main className="flex-1 overflow-auto bg-gray-50">
              <div className="max-w-7xl mx-auto p-6">{children}</div>
            </main>
          </div>
          <Toaster richColors position="top-right" />
        </Providers>
      </body>
    </html>
  );
}
