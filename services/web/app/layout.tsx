import type { Metadata, Viewport } from "next";
import "@fontsource-variable/cormorant-garamond";
import "@fontsource-variable/jost";
import "./globals.css";
import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata: Metadata = {
  title: { default: "Elegance | Modern African luxury, Nairobi", template: "%s | Elegance" },
  description: "Evening wear, tailoring and African prints, made in Kenya. Prices in Kenya shillings.",
};

export const viewport: Viewport = { themeColor: "#0e3b2e", width: "device-width", initialScale: 1 };

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en-KE">
      <body>
        <Header />
        <main>{children}</main>
        <Footer />
      </body>
    </html>
  );
}
