// Filtros da lista, lidos da URL (SP-05 §4.1). Valor fora das opções é ignorado.
import REGIOES from "./regioes.json";
import { AREAS, CONTRATOS, MODALIDADES, PERIODOS } from "./textos";

export type Params = Record<string, string | string[] | undefined>;

export type Filtros = {
  regioes: string[];
  areas: string[];
  modalidades: string[];
  periodo: string;
  contratos: string[];
  pagina: number;
};

export const POR_PAGINA = 50; // CQ-SP05-07
export const OPCOES = {
  regioes: REGIOES as string[],
  areas: [...AREAS] as string[],
  modalidades: Object.keys(MODALIDADES),
  contratos: Object.keys(CONTRATOS),
  periodos: Object.keys(PERIODOS),
};

function lista(v: string | string[] | undefined): string[] {
  if (v === undefined) return [];
  return Array.isArray(v) ? v : [v];
}

function validos(v: string | string[] | undefined, opcoes: string[]): string[] {
  return [...new Set(lista(v).filter((x) => opcoes.includes(x)))];
}

export function lerFiltros(p: Params): Filtros {
  const periodo = lista(p.periodo).find((x) => OPCOES.periodos.includes(x)) ?? "7d";
  const pagina = Math.max(1, Math.floor(Number(lista(p.pagina)[0] ?? "1")) || 1);
  return {
    regioes: validos(p.regiao, OPCOES.regioes),
    areas: validos(p.area, OPCOES.areas),
    modalidades: validos(p.modalidade, OPCOES.modalidades),
    periodo,
    contratos: validos(p.contrato, OPCOES.contratos),
    pagina,
  };
}

/** A URL dos filtros (seleção múltipla repete o parâmetro). */
export function urlDe(f: Filtros, mudar: Partial<Filtros> = {}): string {
  const g = { ...f, ...mudar };
  const q = new URLSearchParams();
  g.regioes.forEach((v) => q.append("regiao", v));
  g.areas.forEach((v) => q.append("area", v));
  g.modalidades.forEach((v) => q.append("modalidade", v));
  if (g.periodo !== "7d") q.set("periodo", g.periodo);
  g.contratos.forEach((v) => q.append("contrato", v));
  if (g.pagina > 1) q.set("pagina", String(g.pagina));
  const s = q.toString();
  return s ? `/?${s}` : "/";
}

function citar(v: string): string {
  return `"${v.replace(/\\/g, "\\\\").replace(/"/g, '\\"')}"`;
}

/** CQ-SP05-03: a região vale só para as não remotas; as remotas passam sempre. */
export function filtroRegiao(regioes: string[]): string | null {
  if (regioes.length === 0) return null;
  return `work_mode.eq.remoto,region.in.(${regioes.map(citar).join(",")})`;
}

/** CQ-SP05-04: o período conta sobre published_at. */
export function inicioDoPeriodo(periodo: string, agora: Date): Date {
  const horas = PERIODOS[periodo]?.horas ?? PERIODOS["7d"].horas;
  return new Date(agora.getTime() - horas * 3600 * 1000);
}
