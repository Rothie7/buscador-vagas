// O que cada linha do card diz (SP-05 §5). Campo ausente não aparece (CQ-SP05-09).
import { CONTRATOS, FONTES, MODALIDADE_NO_CARD, PERIODOS_SALARIO, SENIORIDADES } from "./textos";

export type Vaga = {
  id: number;
  title: string;
  company: string | null;
  snippet: string | null;
  area: string;
  work_mode: string;
  contract: string;
  seniority: string;
  salary_min: number | string | null;
  salary_max: number | string | null;
  salary_period: string | null;
  salary_text: string | null;
  city: string | null;
  state: string | null;
  region: string;
  location_text: string | null;
  url: string;
  published_at: string;
  date_precision: string;
  sources: string[];
  first_seen_at: string;
};

const DIA = 24 * 3600 * 1000;

function reais(v: number | string): string {
  const n = Number(v);
  const temCentavos = Math.round(n * 100) % 100 !== 0;
  return "R$ " + n.toLocaleString("pt-BR", { minimumFractionDigits: temCentavos ? 2 : 0, maximumFractionDigits: 2 });
}

export function salario(v: Pick<Vaga, "salary_min" | "salary_max" | "salary_period" | "salary_text">): string | null {
  const per = v.salary_period ? ` ${PERIODOS_SALARIO[v.salary_period] ?? ""}`.trimEnd() : "";
  const min = v.salary_min === null ? null : Number(v.salary_min);
  const max = v.salary_max === null ? null : Number(v.salary_max);
  if (min !== null && max !== null) return min === max ? `${reais(min)}${per}` : `${reais(min)} a ${reais(max)}${per}`;
  if (max !== null) return `Até ${reais(max)}${per}`;
  if (min !== null) return `A partir de ${reais(min)}${per}`;
  return v.salary_text;
}

/** CQ-SP05-15: «Nova» = publicada há no máximo 48 horas, pela data da fonte (não pela primeira vez vista). */
export function ehNova(v: Pick<Vaga, "published_at" | "date_precision">, agora: Date): boolean {
  if (v.date_precision === "primeira_vez_vista") return false;
  return agora.getTime() - new Date(v.published_at).getTime() <= 2 * DIA;
}

/** O selo de data do card (SP-05 §5, linha 1). */
export function seloData(v: Pick<Vaga, "published_at" | "date_precision">, agora: Date): { nova: boolean; texto: string } {
  if (ehNova(v, agora)) {
    const dias = Math.floor((agora.getTime() - new Date(v.published_at).getTime()) / DIA);
    return { nova: true, texto: dias <= 0 ? "Nova · postada hoje" : `Nova · há ${dias} ${dias === 1 ? "dia" : "dias"}` };
  }
  const t = data(v, agora);
  return { nova: false, texto: t.charAt(0).toUpperCase() + t.slice(1) };
}

export function local(v: Pick<Vaga, "work_mode" | "city" | "state" | "region" | "location_text">): string | null {
  const cidade = v.city ? (v.state ? `${v.city}/${v.state}` : v.city) : null;
  if (v.work_mode === "remoto") return cidade ? `Remoto · ${cidade}` : "Remoto";
  if (cidade) return `${cidade} · ${v.region}`;
  if (v.location_text) return `${v.location_text} · ${v.region}`;
  return v.region;
}

export function linhaTipo(v: Pick<Vaga, "work_mode" | "contract" | "seniority">): string {
  const partes = [MODALIDADE_NO_CARD[v.work_mode] ?? v.work_mode];
  if (v.contract !== "nao_informado" && CONTRATOS[v.contract]) partes.push(CONTRATOS[v.contract]);
  const nivel = SENIORIDADES[v.seniority];
  if (nivel && !partes.includes(nivel)) partes.push(nivel); // estágio é contrato e nível: aparece uma vez
  return partes.join(" · ");
}

function haDias(n: number): string {
  if (n <= 0) return "hoje";
  return n === 1 ? "há 1 dia" : `há ${n} dias`;
}

/** DOC-03 §3.2: o verbo e o «cerca de» dependem da precisão da data. */
export function data(v: Pick<Vaga, "published_at" | "date_precision">, agora: Date): string {
  const dias = Math.floor((agora.getTime() - new Date(v.published_at).getTime()) / DIA);
  const quando = haDias(dias);
  switch (v.date_precision) {
    case "relativa":
      return dias <= 0 ? "postada hoje" : `postada há cerca de ${dias === 1 ? "1 dia" : `${dias} dias`}`;
    case "atualizacao":
      return `atualizada ${quando}`;
    case "primeira_vez_vista":
      return `vista ${quando}`;
    default:
      return `postada ${quando}`;
  }
}

/** SP-05 §5.1 (CQ-SP05-14): uma linha por campo que a vaga tiver, na ordem; sem linha vazia. */
export function textoParaCopiar(v: Vaga): string {
  const linhas = [
    v.title,
    v.company,
    local(v),
    linhaTipo(v),
    salario(v),
    v.snippet,
    `Link: ${v.url}`,
  ];
  return linhas.filter((l): l is string => !!l && l.trim() !== "").join("\n");
}

/** as etiquetas do card: modalidade, contrato e senioridade, as que a vaga tiver */
export function etiquetas(v: Pick<Vaga, "work_mode" | "contract" | "seniority">): string[] {
  return linhaTipo(v).split(" · ");
}

/** SP-05 §4.1.1: «Última busca: hoje às 06:31», «ontem às …» ou «28/11 às …», na hora de Brasília. */
export function ultimaBusca(iso: string | null, agora: Date): string {
  if (!iso) return "Ainda não houve busca";
  const fuso = { timeZone: "America/Sao_Paulo" } as const;
  const dia = (d: Date) => d.toLocaleDateString("pt-BR", fuso);
  const quando = new Date(iso);
  const hora = quando.toLocaleTimeString("pt-BR", { ...fuso, hour: "2-digit", minute: "2-digit" });
  const ontem = new Date(agora.getTime() - 24 * 3600 * 1000);
  const rotulo = dia(quando) === dia(agora) ? "hoje" : dia(quando) === dia(ontem) ? "ontem" : dia(quando).slice(0, 5);
  return `Última busca: ${rotulo} às ${hora}`;
}

export function fontes(sources: string[]): string {
  return sources.map((s) => FONTES[s] ?? s).join(", ");
}
