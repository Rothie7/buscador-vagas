// Link mágico que funciona em qualquer aparelho (SP-05 §3): o e-mail traz um token_hash, e o login só
// acontece quando a pessoa aperta o botão. Assim o link não depende do navegador em que foi pedido, e o
// "clique" automático de antivírus de e-mail não o gasta.
import { redirect } from "next/navigation";
import { clienteDoServidor } from "@/lib/supabase/servidor";
import { TEXTO } from "@/lib/textos";

async function entrar(form: FormData) {
  "use server";
  const tokenHash = String(form.get("token_hash") ?? "");
  if (tokenHash) {
    const sb = await clienteDoServidor();
    const { error } = await sb.auth.verifyOtp({ token_hash: tokenHash, type: "email" });
    if (!error) redirect("/");
  }
  redirect("/entrar?erro=link");
}

export default async function Confirmar({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const p = await searchParams;
  return (
    <main>
      <form className="entrar" action={entrar}>
        <img src="/lavra-logo.png" alt="Lavra" width={50} height={72} />
        <h1>{TEXTO.titulo}</h1>
        <input type="hidden" name="token_hash" value={p.token_hash ?? ""} />
        <p>Falta um clique para entrar.</p>
        <button type="submit" className="principal">Entrar no Buscador</button>
      </form>
    </main>
  );
}
