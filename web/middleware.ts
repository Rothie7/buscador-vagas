// Todo pedido passa aqui (DOC-06 §3): sem sessão vai para /entrar; fora da lista não vê dado;
// /saude só para o mantenedor. As páginas conferem de novo no servidor (CQ-06-03).
import { createServerClient } from "@supabase/ssr";
import { NextResponse, type NextRequest } from "next/server";
import { ehMantenedor, lerLista, temAcesso } from "./lib/acesso";

const LIVRES = ["/entrar", "/auth/callback", "/auth/confirmar", "/auth/fragmento", "/sem-acesso"];

export async function middleware(req: NextRequest) {
  let res = NextResponse.next({ request: req });
  const sb = createServerClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!, {
    cookies: {
      getAll: () => req.cookies.getAll(),
      setAll: (lista) => {
        lista.forEach(({ name, value }) => req.cookies.set(name, value));
        res = NextResponse.next({ request: req });
        lista.forEach(({ name, value, options }) => res.cookies.set(name, value, options));
      },
    },
  });
  const { data } = await sb.auth.getUser();
  const email = data.user?.email ?? null;
  const path = req.nextUrl.pathname;
  if (LIVRES.some((p) => path === p || path.startsWith(p + "/"))) return res;

  if (!email) return NextResponse.redirect(new URL("/entrar", req.url));
  if (!temAcesso(email, lerLista(process.env.ALLOWED_EMAILS))) {
    return NextResponse.redirect(new URL("/sem-acesso", req.url)); // CQ-SP05-02
  }
  if (path.startsWith("/saude") && !ehMantenedor(email, process.env.MAINTAINER_EMAIL)) {
    return new NextResponse("Não encontrado", { status: 404 }); // CQ-SP05-10
  }
  return res;
}

export const config = {
  // arquivos públicos (a logo na tela de entrar) passam sem sessão; nenhum deles tem dado
  matcher: ["/((?!_next/static|_next/image|favicon.ico|.*\\.(?:png|jpg|jpeg|svg|ico|webp)$).*)"],
};
