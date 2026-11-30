// Lista de vagas (SP-05 §4, §5 e o visual aprovado em §5.2).
import { buscarVagas } from "@/lib/dados";
import { lerFiltros, OPCOES, POR_PAGINA, urlDe, type Filtros, type Params } from "@/lib/filtros";
import { etiquetas, fontes, local, salario, seloData, textoParaCopiar, ultimaBusca, type Vaga } from "@/lib/formato";
import { exigirAcesso } from "@/lib/sessao";
import { AREA_COR, CONTRATOS, MODALIDADES, PERIODOS, TEXTO } from "@/lib/textos";
import Copiar from "./Copiar";
import Topo from "./Topo";

export const dynamic = "force-dynamic";

const IconeLocal = () => (
  <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="#5B6782" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <path d="M12 21s-7-6.2-7-11.5A7 7 0 0 1 19 9.5C19 14.8 12 21 12 21z" /><circle cx="12" cy="9.5" r="2.5" />
  </svg>
);
const IconeSalario = () => (
  <svg aria-hidden="true" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
    <rect x="2" y="6" width="20" height="12" rx="2" /><circle cx="12" cy="12" r="2.5" />
  </svg>
);
const IconeFora = () => (
  <svg aria-hidden="true" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round" strokeLinejoin="round">
    <path d="M7 17 17 7M8 7h9v9" />
  </svg>
);
const IconeX = () => (
  <svg aria-hidden="true" width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2.5" strokeLinecap="round">
    <path d="M18 6 6 18M6 6l12 12" />
  </svg>
);

function Card({ v, agora }: { v: Vaga; agora: Date }) {
  const sal = salario(v);
  const selo = seloData(v, agora);
  return (
    <article className="card">
      <div className="linha-topo">
        <span className="area"><span className="bolinha" style={{ background: AREA_COR[v.area] ?? "#ADB5BD" }} />{v.area}</span>
        <span className={selo.nova ? "selo-nova" : "selo-data"}>{selo.texto}</span>
      </div>
      <div>
        <h2>{v.title}</h2>
        {v.company && <div className="empresa">{v.company}</div>}
      </div>
      <div className="local"><IconeLocal />{local(v)}</div>
      <div className="etiquetas">{etiquetas(v).map((e) => <span key={e}>{e}</span>)}</div>
      {sal && <div className="salario"><IconeSalario />{sal}</div>}
      {v.snippet && <p className="trecho">{v.snippet}</p>}
      <div className="rodape">
        <span className="quando">{fontes(v.sources)}</span>
        <div className="botoes">
          <Copiar texto={textoParaCopiar(v)} />
          {/* CQ-SP05-08 */}
          <a className="principal" href={v.url} target="_blank" rel="noopener noreferrer">{TEXTO.verVaga}<IconeFora /></a>
        </div>
      </div>
    </article>
  );
}

function Pilulas({ nome, opcoes, marcadas, textos }: { nome: string; opcoes: string[]; marcadas: string[]; textos?: Record<string, string> }) {
  return (
    <div className="pilulas">
      {opcoes.map((o) => (
        <label key={o} className="pilula">
          <input type="checkbox" name={nome} value={o} defaultChecked={marcadas.includes(o)} />
          {textos?.[o] ?? o}
        </label>
      ))}
    </div>
  );
}

function ativos(f: Filtros): { texto: string; href: string }[] {
  const tirar = (campo: "regioes" | "areas" | "modalidades" | "contratos", valor: string) =>
    urlDe(f, { [campo]: f[campo].filter((x) => x !== valor), pagina: 1 });
  return [
    ...f.modalidades.map((m) => ({ texto: MODALIDADES[m] ?? m, href: tirar("modalidades", m) })),
    ...f.contratos.map((c) => ({ texto: CONTRATOS[c] ?? c, href: tirar("contratos", c) })),
    ...f.regioes.map((r) => ({ texto: r, href: tirar("regioes", r) })),
    ...f.areas.map((a) => ({ texto: a, href: tirar("areas", a) })),
  ];
}

export default async function Lista({ searchParams }: { searchParams: Promise<Params> }) {
  const sessao = await exigirAcesso();
  const f = lerFiltros(await searchParams);
  const agora = new Date();
  const { vagas, total, porArea, bancoVazio, ultimaBusca: ultima } = await buscarVagas(f, agora);
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA));
  const lista = ativos(f);

  return (
    <>
      <Topo links={sessao.mantenedor ? [{ href: "/saude", texto: "Saúde" }] : []} />
      <main className="conteudo">
        <div className="cabeca">
          <div>
            <h1>{total.toLocaleString("pt-BR")} {total === 1 ? "vaga" : "vagas"} para você</h1>
            <p>Das mais recentes para as mais antigas · {ultimaBusca(ultima, agora)}</p>
          </div>
          <nav className="periodo" aria-label="Período">
            {OPCOES.periodos.map((p) => (
              <a key={p} href={urlDe(f, { periodo: p, pagina: 1 })} aria-current={f.periodo === p ? "true" : undefined}>
                {PERIODOS[p].rotulo.replace("Últimas ", "").replace("Últimos ", "")}
              </a>
            ))}
          </nav>
        </div>

        <input type="checkbox" id="abre-filtros" className="sr-only" />
        <label htmlFor="abre-filtros" className="botao-filtros">
          Filtros {lista.length > 0 && <span className="num">{lista.length}</span>}
        </label>

        <div className="layout">
          <aside className="painel" aria-label="Filtros">
            <form method="get" action="/">
              <input type="hidden" name="periodo" value={f.periodo} />
              <div className="titulo-painel"><span>Filtros</span><a href={urlDe(f, { regioes: [], areas: [], modalidades: [], contratos: [], pagina: 1 })}>Limpar</a></div>
              <fieldset>
                <legend>Modalidade</legend>
                <Pilulas nome="modalidade" opcoes={OPCOES.modalidades} marcadas={f.modalidades} textos={MODALIDADES} />
              </fieldset>
              <fieldset>
                <legend>Contrato</legend>
                <Pilulas nome="contrato" opcoes={OPCOES.contratos} marcadas={f.contratos} textos={CONTRATOS} />
              </fieldset>
              <fieldset>
                <legend>Região do RJ</legend>
                <p className="dica">Vale só para vagas presenciais e híbridas</p>
                <Pilulas nome="regiao" opcoes={OPCOES.regioes} marcadas={f.regioes} />
              </fieldset>
              <fieldset>
                <legend>Área</legend>
                <div className="areas">
                  {OPCOES.areas.map((a) => (
                    <label key={a} className="linha-area">
                      <input type="checkbox" name="area" value={a} defaultChecked={f.areas.includes(a)} />
                      <span className="nome"><span className="bolinha" style={{ background: AREA_COR[a] }} />{a}</span>
                      <span className="conta">{porArea[a] ?? 0}</span>
                    </label>
                  ))}
                </div>
              </fieldset>
              <div className="acoes"><button type="submit" className="principal">Aplicar filtros</button></div>
            </form>
          </aside>

          <section className="resultados" aria-label="Vagas">
            {lista.length > 0 && (
              <div className="ativos">
                <span>Filtrando por</span>
                {lista.map((a) => <a key={a.href + a.texto} href={a.href} aria-label={`Tirar o filtro ${a.texto}`}>{a.texto}<IconeX /></a>)}
              </div>
            )}

            {vagas.length === 0 ? (
              <p className="vazio">{bancoVazio ? TEXTO.bancoVazio : TEXTO.semResultado}</p>
            ) : (
              <div className="cards">{vagas.map((v) => <Card key={v.id} v={v} agora={agora} />)}</div>
            )}

            {paginas > 1 && (
              <nav className="paginas" aria-label="Páginas">
                {f.pagina > 1 && <a className="secundario" href={urlDe(f, { pagina: f.pagina - 1 })}>Anterior</a>}
                <span>página {f.pagina} de {paginas}</span>
                {f.pagina < paginas && <a className="secundario" href={urlDe(f, { pagina: f.pagina + 1 })}>Próxima</a>}
              </nav>
            )}
          </section>
        </div>
      </main>
    </>
  );
}
