// Leituras do site (SP-05 §4 e §6). Nenhuma escrita (CQ-04-01).
import "server-only";
import { clienteAdmin } from "./supabase/admin";
import { filtroRegiao, inicioDoPeriodo, POR_PAGINA, type Filtros } from "./filtros";
import type { Vaga } from "./formato";
import type { Passagem } from "./saude";
import { AREAS } from "./textos";

const COLUNAS =
  "id,title,company,snippet,area,work_mode,contract,seniority,salary_min,salary_max,salary_period,salary_text," +
  "city,state,region,location_text,url,published_at,date_precision,sources,first_seen_at";

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function aplicar(q: any, f: Filtros, agora: Date, semArea = false): any {
  let r = q.gte("published_at", inicioDoPeriodo(f.periodo, agora).toISOString());
  if (f.modalidades.length) r = r.in("work_mode", f.modalidades);
  if (f.contratos.length) r = r.in("contract", f.contratos);
  if (!semArea && f.areas.length) r = r.in("area", f.areas);
  const regiao = filtroRegiao(f.regioes);
  if (regiao) r = r.or(regiao);
  return r;
}

export type Lista = { vagas: Vaga[]; total: number; porArea: Record<string, number>; bancoVazio: boolean; ultimaBusca: string | null };

export async function buscarVagas(f: Filtros, agora: Date): Promise<Lista> {
  const sb = clienteAdmin();
  const de = (f.pagina - 1) * POR_PAGINA;
  const pagina = aplicar(sb.from("jobs").select(COLUNAS, { count: "exact" }), f, agora)
    .order("published_at", { ascending: false })     // CQ-SP05-06
    .order("first_seen_at", { ascending: false })
    .order("id", { ascending: false })
    .range(de, de + POR_PAGINA - 1);
  // CQ-SP05-05: a contagem de cada área considera todos os filtros, menos o de área
  const contagens = AREAS.map((a) =>
    aplicar(sb.from("jobs").select("id", { count: "exact", head: true }), f, agora, true).eq("area", a),
  );
  const tudo = sb.from("jobs").select("id", { count: "exact", head: true });
  // CQ-SP05-16: a última busca concluída
  const ultima = sb.from("collector_runs").select("finished_at").eq("status", "ok").not("finished_at", "is", null)
    .order("finished_at", { ascending: false }).limit(1);
  const [res, todas, ult, ...porArea] = await Promise.all([pagina, tudo, ultima, ...contagens]);
  if (res.error) throw new Error(`jobs: ${res.error.message}`);
  return {
    vagas: (res.data ?? []) as unknown as Vaga[],
    total: res.count ?? 0,
    porArea: Object.fromEntries(AREAS.map((a, i) => [a, porArea[i].count ?? 0])),
    bancoVazio: (todas.count ?? 0) === 0,
    ultimaBusca: (ult.data?.[0]?.finished_at as string | undefined) ?? null,
  };
}

export type Saude = {
  passagens: Passagem[];
  classificacao: { pendentes: number; pendente_mais_antiga: string | null; ultima_classificacao: string | null };
  bancoBytes: number | null;
  vagas: { total: number; novas24h: number; descartes24h: Record<string, number> };
};

const MOTIVOS = ["fora_do_rj", "sem_link", "sem_titulo", "banco_de_talentos"];

export async function lerSaude(agora: Date): Promise<Saude> {
  const sb = clienteAdmin();
  const dia = new Date(agora.getTime() - 24 * 3600 * 1000).toISOString();
  const [runs, cls, tam, total, novas, ...desc] = await Promise.all([
    sb.from("collector_runs").select("*").order("started_at", { ascending: false }).limit(300),
    sb.rpc("saude_classificacao"),
    sb.rpc("db_size_bytes"),
    sb.from("jobs").select("id", { count: "exact", head: true }),
    sb.from("jobs").select("id", { count: "exact", head: true }).gte("first_seen_at", dia),
    ...MOTIVOS.map((m) =>
      sb.from("raw_jobs").select("id", { count: "exact", head: true }).eq("discard_reason", m).gte("normalized_at", dia),
    ),
  ]);
  if (runs.error) throw new Error(`collector_runs: ${runs.error.message}`);
  const linha = Array.isArray(cls.data) ? cls.data[0] : cls.data;
  return {
    passagens: (runs.data ?? []) as Passagem[],
    classificacao: {
      pendentes: Number(linha?.pendentes ?? 0),
      pendente_mais_antiga: linha?.pendente_mais_antiga ?? null,
      ultima_classificacao: linha?.ultima_classificacao ?? null,
    },
    bancoBytes: typeof tam.data === "number" ? tam.data : tam.data ? Number(tam.data) : null,
    vagas: {
      total: total.count ?? 0,
      novas24h: novas.count ?? 0,
      descartes24h: Object.fromEntries(MOTIVOS.map((m, i) => [m, desc[i].count ?? 0])),
    },
  };
}
