// Regras da página de saúde (SP-05 §6). Sem banco: recebem as linhas e a hora.

export type Passagem = {
  id: number;
  batch_id: string;
  source: string;
  status: "rodando" | "ok" | "erro" | "bloqueado" | "pulada";
  started_at: string;
  finished_at: string | null;
  jobs_read: number;
  jobs_new: number;
  queries_failed: number;
  error: string | null;
};

export type Cor = "vermelho" | "amarelo" | "cinza" | "verde";
const HORA = 3600 * 1000;

/** Cor da fonte pela primeira linha que vale (SP-05 §6). `passagens`: da mais nova para a mais velha. */
export function corDaFonte(passagens: Passagem[], agora: Date): Cor {
  const presa = passagens.some((p) => p.status === "rodando" && agora.getTime() - Date.parse(p.started_at) > 2 * HORA);
  const ultimaQueConta = passagens.find((p) => p.status !== "pulada");
  if (presa || (ultimaQueConta && (ultimaQueConta.status === "erro" || ultimaQueConta.status === "bloqueado"))) {
    return "vermelho"; // CQ-SP05-12
  }
  const oks = passagens.filter((p) => p.status === "ok");
  if ((oks.length >= 3 && oks.slice(0, 3).every((p) => p.jobs_new === 0)) || (oks[0] && oks[0].queries_failed > 0)) {
    return "amarelo";
  }
  if (passagens[0]?.status === "pulada") return "cinza";
  return "verde";
}

/** CQ-SP05-11: nenhuma passagem nas últimas 36 horas. */
export function semRodada36h(ultimoInicio: string | null, agora: Date): boolean {
  return ultimoInicio === null || agora.getTime() - Date.parse(ultimoInicio) > 36 * HORA;
}

/** CQ-SP05-13: alguma bruta pendente com last_seen_at de mais de 36 horas. */
export function classificacaoParada(pendenteMaisAntiga: string | null, agora: Date): boolean {
  return pendenteMaisAntiga !== null && agora.getTime() - Date.parse(pendenteMaisAntiga) > 36 * HORA;
}

/** Do primeiro started_at ao último finished_at do mesmo batch_id. */
export function duracaoDaRodada(passagens: Passagem[]): { inicio: string; fim: string | null; segundos: number | null } | null {
  if (passagens.length === 0) return null;
  const inicio = passagens.map((p) => p.started_at).sort()[0];
  const fins = passagens.map((p) => p.finished_at);
  const fim = fins.includes(null) ? null : (fins as string[]).sort().slice(-1)[0];
  return { inicio, fim, segundos: fim ? Math.round((Date.parse(fim) - Date.parse(inicio)) / 1000) : null };
}
