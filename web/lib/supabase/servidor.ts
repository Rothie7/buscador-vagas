// Cliente do Supabase Auth no servidor, com a sessão nos cookies (chave pública: só login).
import { createServerClient } from "@supabase/ssr";
import { cookies } from "next/headers";

export async function clienteDoServidor() {
  const loja = await cookies();
  return createServerClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!, {
    cookies: {
      getAll: () => loja.getAll(),
      setAll: (lista) => {
        try {
          lista.forEach(({ name, value, options }) => loja.set(name, value, options));
        } catch {
          // chamado de um Server Component: o middleware já renova a sessão
        }
      },
    },
  });
}
