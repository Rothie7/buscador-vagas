// A autorização acontece no servidor, em cada página, além do middleware (DOC-06 CQ-06-03).
import "server-only";
import { redirect, notFound } from "next/navigation";
import { ehMantenedor, lerLista, temAcesso } from "./acesso";
import { clienteDoServidor } from "./supabase/servidor";

export async function exigirAcesso(): Promise<{ email: string; mantenedor: boolean }> {
  const sb = await clienteDoServidor();
  const { data } = await sb.auth.getUser();
  const email = data.user?.email ?? null;
  if (!email) redirect("/entrar");
  if (!temAcesso(email, lerLista(process.env.ALLOWED_EMAILS))) redirect("/sem-acesso");
  return { email, mantenedor: ehMantenedor(email, process.env.MAINTAINER_EMAIL) };
}

export async function exigirMantenedor(): Promise<{ email: string }> {
  const s = await exigirAcesso();
  if (!s.mantenedor) notFound(); // CQ-SP05-10
  return { email: s.email };
}
