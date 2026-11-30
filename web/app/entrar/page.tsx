// Tela de entrar (SP-05 §3; AD-29): e-mail e senha. O erro é o mesmo para e-mail desconhecido e senha
// errada, para não dizer quem tem acesso (CQ-SP05-01). Não há cadastro: os usuários são criados à mão (CQ-06-02).
import { redirect } from "next/navigation";
import { clienteDoServidor } from "@/lib/supabase/servidor";
import { TEXTO } from "@/lib/textos";

async function entrar(form: FormData) {
  "use server";
  const email = String(form.get("email") ?? "").trim();
  const password = String(form.get("senha") ?? "");
  let ok = false;
  if (email && password) {
    const sb = await clienteDoServidor();
    const { error } = await sb.auth.signInWithPassword({ email, password });
    ok = !error;
  }
  redirect(ok ? "/" : "/entrar?erro=1");
}

export default async function Entrar({ searchParams }: { searchParams: Promise<Record<string, string | undefined>> }) {
  const p = await searchParams;
  return (
    <main>
      <form className="entrar" action={entrar}>
        <img src="/lavra-logo.png" alt="Lavra" width={50} height={72} />
        <h1>{TEXTO.titulo}</h1>
        <label htmlFor="email">{TEXTO.campoEmail}</label>
        <input id="email" name="email" type="email" autoComplete="username" required />
        <label htmlFor="senha" style={{ marginTop: 12 }}>{TEXTO.campoSenha}</label>
        <input id="senha" name="senha" type="password" autoComplete="current-password" required />
        <button type="submit" className="principal">{TEXTO.botaoEntrar}</button>
        {p.erro && <p className="aviso erro">{TEXTO.erroLogin}</p>}
      </form>
    </main>
  );
}
