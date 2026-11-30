import type { Metadata, Viewport } from "next";
import { Inter, Nunito } from "next/font/google";
import "./globals.css";

const inter = Inter({ subsets: ["latin"], weight: ["400", "500", "600"], variable: "--fonte-texto" });
const nunito = Nunito({ subsets: ["latin"], weight: ["700", "800"], variable: "--fonte-titulo" });

export const metadata: Metadata = {
  title: "Buscador de Vagas",
  robots: { index: false, follow: false },
  icons: { icon: "/lavra-logo.png" },
};

export const viewport: Viewport = { width: "device-width", initialScale: 1, themeColor: "#C2410C" };

export default function Layout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="pt-BR" className={`${inter.variable} ${nunito.variable}`}>
      <body>{children}</body>
    </html>
  );
}
