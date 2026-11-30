"use client";
// Volta do link mágico no fluxo implícito: a sessão vem no próprio link (#access_token=…), então funciona
// em qualquer aparelho e navegador, sem depender de onde o link foi pedido (SP-05 §3).
import { createBrowserClient } from "@supabase/ssr";
import { useEffect, useState } from "react";

export default function Fragmento() {
  const [erro, setErro] = useState(false);
  useEffect(() => {
    const p = new URLSearchParams(window.location.hash.slice(1));
    const access_token = p.get("access_token");
    const refresh_token = p.get("refresh_token");
    if (!access_token || !refresh_token) {
      setErro(true);
      return;
    }
    const sb = createBrowserClient(process.env.NEXT_PUBLIC_SUPABASE_URL!, process.env.NEXT_PUBLIC_SUPABASE_ANON_KEY!);
    sb.auth.setSession({ access_token, refresh_token }).then(({ error }) => {
      if (error) setErro(true);
      else window.location.replace("/");
    });
  }, []);
  return (
    <main>
      <div className="entrar">
        <img src="/lavra-logo.png" alt="Lavra" width={50} height={72} />
        <h1>Buscador de Vagas</h1>
        {erro ? (
          <p className="aviso erro">Este link não vale mais. <a href="/entrar">Peça outro.</a></p>
        ) : (
          <p className="aviso">Entrando…</p>
        )}
      </div>
    </main>
  );
}
