// SP-05 sem banco e sem navegador: filtros, card, cores da saúde, acesso; e as cláusulas lidas no código.
import { readFileSync, readdirSync, statSync } from "node:fs";
import { join } from "node:path";
import { describe, expect, it } from "vitest";
import { ehMantenedor, lerLista, temAcesso } from "../lib/acesso";
import { filtroRegiao, inicioDoPeriodo, lerFiltros, urlDe } from "../lib/filtros";
import { data, ehNova, linhaTipo, local, salario, seloData, textoParaCopiar, ultimaBusca } from "../lib/formato";
import { classificacaoParada, corDaFonte, semRodada36h, type Passagem } from "../lib/saude";

const AGORA = new Date("2026-11-30T12:00:00Z");
const h = (horas: number) => new Date(AGORA.getTime() - horas * 3600e3).toISOString();

describe("§4.1 filtros", () => {
  it("lê a URL, repete o parâmetro na seleção múltipla e ignora valor fora da lista", () => {
    const f = lerFiltros({ regiao: ["Não identificada", "Lua"], modalidade: "remoto", area: "Esportes", periodo: "99d" });
    expect(f).toEqual({ regioes: ["Não identificada"], areas: [], modalidades: ["remoto"], periodo: "7d", contratos: [], pagina: 1 });
    expect(urlDe(f)).toBe("/?regiao=N%C3%A3o+identificada&modalidade=remoto");
  });

  it("CQ-SP05-03: a região vale só para as não remotas", () => {
    expect(filtroRegiao([])).toBeNull();
    expect(filtroRegiao(["Baixada Fluminense"])).toBe('work_mode.eq.remoto,region.in.("Baixada Fluminense")');
  });

  it("CQ-SP05-04: o período conta para trás a partir de agora", () => {
    expect(inicioDoPeriodo("24h", AGORA).toISOString()).toBe("2026-11-29T12:00:00.000Z");
    expect(inicioDoPeriodo("7d", AGORA).toISOString()).toBe("2026-11-23T12:00:00.000Z");
  });

  it("CQ-SP05-07: página inválida vira 1", () => {
    expect(lerFiltros({ pagina: "-3" }).pagina).toBe(1);
    expect(lerFiltros({ pagina: "2" }).pagina).toBe(2);
  });
});

describe("§5 card", () => {
  const base = { salary_min: null, salary_max: null, salary_period: null, salary_text: null };
  it.each([
    [{ ...base, salary_min: "2500.00", salary_max: "3000.00", salary_period: "mes" }, "R$ 2.500 a R$ 3.000 por mês"],
    [{ ...base, salary_max: 2000, salary_period: "mes" }, "Até R$ 2.000 por mês"],
    [{ ...base, salary_min: 1800, salary_period: "mes" }, "A partir de R$ 1.800 por mês"],
    [{ ...base, salary_min: 25, salary_max: 25, salary_period: "hora" }, "R$ 25 por hora"],
    [{ ...base, salary_text: "A combinar" }, "A combinar"],
    [base, null],
  ])("salário %#", (v, esperado) => expect(salario(v as never)).toBe(esperado));

  it("linha 3: cidade e região; remota diz Remoto", () => {
    expect(local({ work_mode: "presencial", city: "Duque de Caxias", state: "RJ", region: "Baixada Fluminense", location_text: null }))
      .toBe("Duque de Caxias/RJ · Baixada Fluminense");
    expect(local({ work_mode: "remoto", city: null, state: null, region: "Remoto", location_text: null })).toBe("Remoto");
  });

  it("linha 4 e CQ-SP05-09: contrato e senioridade ausentes não aparecem; a modalidade sempre", () => {
    expect(linhaTipo({ work_mode: "presencial", contract: "clt", seniority: "junior" })).toBe("Presencial · CLT · Júnior");
    expect(linhaTipo({ work_mode: "nao_informada", contract: "nao_informado", seniority: "nao_informada" }))
      .toBe("Modalidade não informada");
  });

  it("estágio como contrato e como nível aparece uma vez só", () => {
    expect(linhaTipo({ work_mode: "presencial", contract: "estagio", seniority: "estagio" })).toBe("Presencial · Estágio");
  });

  it("linha 8: a data pela precisão (DOC-03 §3.2)", () => {
    expect(data({ published_at: h(50), date_precision: "exata" }, AGORA)).toBe("postada há 2 dias");
    expect(data({ published_at: h(50), date_precision: "relativa" }, AGORA)).toBe("postada há cerca de 2 dias");
    expect(data({ published_at: h(30), date_precision: "atualizacao" }, AGORA)).toBe("atualizada há 1 dia");
    expect(data({ published_at: h(3), date_precision: "primeira_vez_vista" }, AGORA)).toBe("vista hoje");
  });

  it("CQ-SP05-15: nova = publicada há no máximo 48 horas, e o selo diz os dias", () => {
    expect(ehNova({ published_at: h(47), date_precision: "exata" }, AGORA)).toBe(true);
    expect(ehNova({ published_at: h(49), date_precision: "exata" }, AGORA)).toBe(false);
    expect(ehNova({ published_at: h(2), date_precision: "primeira_vez_vista" }, AGORA)).toBe(false);
    expect(seloData({ published_at: h(3), date_precision: "exata" }, AGORA)).toEqual({ nova: true, texto: "Nova · postada hoje" });
    expect(seloData({ published_at: h(30), date_precision: "exata" }, AGORA)).toEqual({ nova: true, texto: "Nova · há 1 dia" });
    expect(seloData({ published_at: h(24 * 5 + 2), date_precision: "exata" }, AGORA)).toEqual({ nova: false, texto: "Postada há 5 dias" });
    expect(seloData({ published_at: h(24 * 3), date_precision: "atualizacao" }, AGORA).texto).toBe("Atualizada há 3 dias");
  });
});

describe("§6 saúde", () => {
  const p = (status: Passagem["status"], horas: number, extra: Partial<Passagem> = {}): Passagem => ({
    id: horas, batch_id: String(horas), source: "gupy", status, started_at: h(horas),
    finished_at: status === "rodando" ? null : h(horas - 0.1), jobs_read: 10, jobs_new: 5, queries_failed: 0, error: null, ...extra,
  });

  it.each([
    ["vermelho: a última que não é pulada deu erro", [p("pulada", 1), p("erro", 25)], "vermelho"],
    ["vermelho: rodando há mais de 2 horas (CQ-SP05-12)", [p("rodando", 3), p("ok", 25)], "vermelho"],
    ["amarelo: 3 ok seguidas sem vaga nova", [p("ok", 1, { jobs_new: 0 }), p("ok", 25, { jobs_new: 0 }), p("ok", 49, { jobs_new: 0 })], "amarelo"],
    ["amarelo: a última ok teve busca com erro", [p("ok", 1, { queries_failed: 1 })], "amarelo"],
    ["cinza: a última é pulada", [p("pulada", 1), p("ok", 25)], "cinza"],
    ["verde: o resto", [p("ok", 1)], "verde"],
    ["vermelho vence amarelo", [p("bloqueado", 1), p("ok", 25, { queries_failed: 2 })], "vermelho"],
  ])("%s", (_nome, passagens, cor) => expect(corDaFonte(passagens as Passagem[], AGORA)).toBe(cor));

  it("CQ-SP05-11: faixa sem rodada em 36 horas", () => {
    expect(semRodada36h(h(37), AGORA)).toBe(true);
    expect(semRodada36h(h(20), AGORA)).toBe(false);
    expect(semRodada36h(null, AGORA)).toBe(true);
  });

  it("CQ-SP05-13: a tabela da classificação parada", () => {
    expect(classificacaoParada(null, AGORA)).toBe(false);   // 0 esperando
    expect(classificacaoParada(h(3), AGORA)).toBe(false);   // 120 esperando, a mais antiga de 3 horas
    expect(classificacaoParada(h(40), AGORA)).toBe(true);   // 340 esperando, a mais antiga de 40 horas
  });
});

describe("DOC-06 acesso", () => {
  const lista = lerLista(" PESSOA@exemplo.invalid , outra@exemplo.invalid ");
  it("lista sem diferença de maiúsculas e espaços", () => {
    expect(temAcesso("pessoa@exemplo.invalid", lista)).toBe(true);
    expect(temAcesso("terceira@exemplo.invalid", lista)).toBe(false);
    expect(temAcesso(null, lista)).toBe(false);
  });
  it("mantenedor", () => {
    expect(ehMantenedor("OUTRA@exemplo.invalid", "outra@exemplo.invalid")).toBe(true);
    expect(ehMantenedor("pessoa@exemplo.invalid", undefined)).toBe(false);
  });
});

// ---------- cláusulas conferidas no código ----------

const RAIZ = join(__dirname, "..");
function arquivos(dir: string): string[] {
  return readdirSync(dir).flatMap((n) => {
    const p = join(dir, n);
    if (["node_modules", ".next", "tests"].includes(n)) return [];
    return statSync(p).isDirectory() ? arquivos(p) : /\.(ts|tsx)$/.test(n) ? [p] : [];
  });
}
const CODIGO = arquivos(RAIZ).map((p) => ({ p, t: readFileSync(p, "utf8") }));

describe("cláusulas", () => {
  it("CQ-04-01: o site não escreve em nenhuma tabela", () => {
    const escreve = /\.(insert|update|upsert|delete)\s*\(/;
    expect(CODIGO.filter((c) => escreve.test(c.t)).map((c) => c.p)).toEqual([]);
    const rpcs = CODIGO.flatMap((c) => [...c.t.matchAll(/\.rpc\(\s*"([^"]+)"/g)].map((m) => m[1]));
    expect(new Set(rpcs)).toEqual(new Set(["saude_classificacao", "db_size_bytes"]));
  });

  it("CQ-06-04: a chave de serviço só no servidor", () => {
    expect(CODIGO.some((c) => /NEXT_PUBLIC_SUPABASE_SERVICE/.test(c.t))).toBe(false);
    const usam = CODIGO.filter((c) => c.t.includes("SUPABASE_SERVICE_ROLE_KEY"));
    expect(usam.length).toBe(1);
    expect(usam[0].t).toContain('import "server-only"');
  });

  it("CQ-SP05-08: Ver vaga abre em nova aba com noopener noreferrer", () => {
    const pagina = CODIGO.find((c) => c.p.endsWith(join("app", "page.tsx")))!.t;
    expect(pagina).toMatch(/target="_blank" rel="noopener noreferrer"/);
  });

  it("CQ-06-02 e AD-29: login com senha, sem cadastro e sem link mágico", () => {
    const entrar = CODIGO.find((c) => c.p.endsWith(join("entrar", "page.tsx")))!.t;
    expect(entrar).toContain("signInWithPassword");
    expect(CODIGO.some((c) => /\.signUp\(|signInWithOtp/.test(c.t))).toBe(false);
  });

  it("CQ-SP05-01: um erro só para e-mail desconhecido e senha errada", () => {
    const entrar = CODIGO.find((c) => c.p.endsWith(join("entrar", "page.tsx")))!.t;
    expect(entrar.match(/\/entrar\?erro=/g)?.length).toBe(1);
  });
});

describe("§5.1 botão Copiar (CQ-SP05-14)", () => {
  const vaga = {
    id: 1, title: "Assistente Administrativo", company: "Empresa X", snippet: "Atendimento e rotina de escritório.",
    area: "Administrativo", work_mode: "presencial", contract: "clt", seniority: "junior",
    salary_min: "2500.00", salary_max: "3000.00", salary_period: "mes", salary_text: null,
    city: "Duque de Caxias", state: "RJ", region: "Baixada Fluminense", location_text: null,
    url: "https://exemplo.invalid/v/1", published_at: h(10), date_precision: "exata", sources: ["gupy"], first_seen_at: h(10),
  };
  it("uma linha por campo, na ordem, com o link no fim", () => {
    expect(textoParaCopiar(vaga)).toBe([
      "Assistente Administrativo", "Empresa X", "Duque de Caxias/RJ · Baixada Fluminense", "Presencial · CLT · Júnior",
      "R$ 2.500 a R$ 3.000 por mês", "Atendimento e rotina de escritório.", "Link: https://exemplo.invalid/v/1",
    ].join("\n"));
  });
  it("campo ausente não vira linha vazia", () => {
    const t = textoParaCopiar({ ...vaga, company: null, snippet: null, salary_min: null, salary_max: null, salary_period: null });
    expect(t.split("\n")).toHaveLength(4);
    expect(t).not.toMatch(/\n\n/);
  });
});
describe("§4.1.1 última busca (CQ-SP05-16)", () => {
  const agora = new Date("2026-11-30T15:00:00Z");            // 12:00 em Brasília
  it("hoje, ontem ou a data, na hora de Brasília", () => {
    expect(ultimaBusca("2026-11-30T09:31:00Z", agora)).toBe("Última busca: hoje às 06:31");
    expect(ultimaBusca("2026-11-29T09:28:00Z", agora)).toBe("Última busca: ontem às 06:28");
    expect(ultimaBusca("2026-11-28T09:30:00Z", agora)).toBe("Última busca: 28/11 às 06:30");
    expect(ultimaBusca("2026-11-30T02:15:00Z", agora)).toBe("Última busca: ontem às 23:15");   // 02:15 UTC ainda é ontem em Brasília
    expect(ultimaBusca(null, agora)).toBe("Ainda não houve busca");
  });
});