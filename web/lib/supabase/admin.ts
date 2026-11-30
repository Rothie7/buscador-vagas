// Leitura dos dados com a chave de serviço: só no servidor (DOC-06 CQ-06-04).
import "server-only";
import { createClient } from "@supabase/supabase-js";

export function clienteAdmin() {
  return createClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.SUPABASE_SERVICE_ROLE_KEY!, {
    auth: { persistSession: false, autoRefreshToken: false },
  });
}
