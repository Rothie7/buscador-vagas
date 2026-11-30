// Volta do link mágico: troca o código pela sessão; link vencido ou usado volta a /entrar (SP-05 §3).
import { NextResponse, type NextRequest } from "next/server";
import { clienteDoServidor } from "@/lib/supabase/servidor";

export async function GET(req: NextRequest) {
  const code = req.nextUrl.searchParams.get("code");
  if (code) {
    const sb = await clienteDoServidor();
    const { error } = await sb.auth.exchangeCodeForSession(code);
    if (!error) return NextResponse.redirect(new URL("/", req.url));
  }
  return NextResponse.redirect(new URL("/entrar?erro=link", req.url));
}
