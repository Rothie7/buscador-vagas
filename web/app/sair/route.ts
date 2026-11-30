import { NextResponse, type NextRequest } from "next/server";
import { clienteDoServidor } from "@/lib/supabase/servidor";

export async function POST(req: NextRequest) {
  const sb = await clienteDoServidor();
  await sb.auth.signOut();
  return NextResponse.redirect(new URL("/entrar", req.url), { status: 303 });
}
