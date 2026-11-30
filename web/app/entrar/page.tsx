// Tela de entrar (SP-05 §3): nunca diz se o e-mail está na lista (CQ-SP05-01).
import { headers } from "next/headers";
import { redirect } from "next/navigation";
import { clienteDoServidor } from "@/lib/supabase/servidor";
import { TEXTO } from "@/lib/textos";

async function enviar(form: FormData) {
  "use server";
  const email = String(form.get("email") ?? "").trim();
  if (email) {
    const h = await headers();
    const origem = `${h.get("x-forwarded-proto") ?? "https"}://${h.get("x-forwarded-host") ?? h.get("host")}`;
    const sb = await clienteDoServidor();
    // shouldCreateUser: false — o cadastro aberto fica desligado (CQ-06-02); erro não é mostrado
    await sb.auth.signInWithOtp({ email, options: { shouldCreateUser: false, emailRedirectTo: `${origem}/auth/callback` } });
  }
  redirect("/entrar?enviado=1");
}

export default async function Entrar({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const p = await searchParams;
  return (
    <main>
      <form className="entrar" action={enviar}>
        <img src="/lavra-logo.png" alt="Lavra" width={50} height={72} />
        <h1>{TEXTO.titulo}</h1>
        <label htmlFor="email">{TEXTO.campoEmail}</label>
        <input id="email" name="email" type="email" autoComplete="email" required />
        <button type="submit" className="principal">{TEXTO.botaoEntrar}</button>
        {p.enviado && <p className="aviso">{TEXTO.depoisDeEnviar}</p>}
        {p.erro === "link" && <p className="aviso erro">{TEXTO.linkInvalido}</p>}
      </form>
    </main>
  );
}
