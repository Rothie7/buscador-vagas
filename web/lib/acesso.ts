// Quem entra (DOC-06 §3): a lista de acesso e o mantenedor vêm das variáveis da Vercel, nunca do código.

export function lerLista(valor: string | undefined): string[] {
  return (valor ?? "")
    .split(",")
    .map((e) => e.trim().toLowerCase())
    .filter(Boolean);
}

export function temAcesso(email: string | null | undefined, lista: string[]): boolean {
  return !!email && lista.includes(email.trim().toLowerCase());
}

export function ehMantenedor(email: string | null | undefined, mantenedor: string | undefined): boolean {
  return !!email && !!mantenedor && email.trim().toLowerCase() === mantenedor.trim().toLowerCase();
}
