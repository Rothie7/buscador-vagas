// Lista de vagas (SP-05 §4 e §5).
import { buscarVagas } from "@/lib/dados";
import { lerFiltros, OPCOES, POR_PAGINA, urlDe, type Params } from "@/lib/filtros";
import { data, ehNova, fontes, linhaTipo, local, salario, type Vaga } from "@/lib/formato";
import { exigirAcesso } from "@/lib/sessao";
import { CONTRATOS, MODALIDADES, PERIODOS, TEXTO } from "@/lib/textos";

export const dynamic = "force-dynamic";

function Card({ v, agora }: { v: Vaga; agora: Date }) {
  const sal = salario(v);
  return (
    <article className="card">
      <span className="t">
        {v.title}
        {ehNova(v.first_seen_at, agora) && <span className="selo">nova</span>}
      </span>
      {v.company && <span className="l">{v.company}</span>}
      <span className="l">{local(v)}</span>
      <span className="l">{linhaTipo(v)}</span>
      {sal && <span className="l">{sal}</span>}
      {v.snippet && <span className="s">{v.snippet}</span>}
      <span className="s">{v.area}</span>
      <span className="s">
        {data(v, agora)} · {fontes(v.sources)}
      </span>
      {/* CQ-SP05-08 */}
      <a className="botao ver" href={v.url} target="_blank" rel="noopener noreferrer">
        {TEXTO.verVaga}
      </a>
    </article>
  );
}

function Caixas({ nome, rotulo, opcoes, marcadas, textos, contas }: {
  nome: string; rotulo: string; opcoes: string[]; marcadas: string[];
  textos?: Record<string, string>; contas?: Record<string, number>;
}) {
  return (
    <fieldset>
      <legend>{rotulo}</legend>
      {opcoes.map((o) => (
        <label key={o}>
          <input type="checkbox" name={nome} value={o} defaultChecked={marcadas.includes(o)} /> {textos?.[o] ?? o}
          {contas && <span className="conta"> ({contas[o] ?? 0})</span>}
        </label>
      ))}
    </fieldset>
  );
}

export default async function Lista({ searchParams }: { searchParams: Promise<Params> }) {
  const sessao = await exigirAcesso();
  const f = lerFiltros(await searchParams);
  const agora = new Date();
  const { vagas, total, porArea, bancoVazio } = await buscarVagas(f, agora);
  const paginas = Math.max(1, Math.ceil(total / POR_PAGINA));

  return (
    <main>
      <header className="topo">
        <h1>{TEXTO.titulo}</h1>
        <nav>
          {sessao.mantenedor && <a href="/saude">Saúde</a>}
          <form action="/sair" method="post"><button type="submit" className="link">Sair</button></form>
        </nav>
      </header>

      <details className="filtros" open={false}>
        <summary>Filtros</summary>
        <form method="get" action="/">
          <div className="grupos">
            <Caixas nome="regiao" rotulo="Região (só vagas não remotas)" opcoes={OPCOES.regioes} marcadas={f.regioes} />
            <Caixas nome="modalidade" rotulo="Modalidade" opcoes={OPCOES.modalidades} marcadas={f.modalidades} textos={MODALIDADES} />
            <fieldset>
              <legend>Período</legend>
              {OPCOES.periodos.map((p) => (
                <label key={p}>
                  <input type="radio" name="periodo" value={p} defaultChecked={f.periodo === p} /> {PERIODOS[p].rotulo}
                </label>
              ))}
            </fieldset>
            <Caixas nome="contrato" rotulo="Contrato" opcoes={OPCOES.contratos} marcadas={f.contratos} textos={CONTRATOS} />
            <Caixas nome="area" rotulo="Área" opcoes={OPCOES.areas} marcadas={f.areas} contas={porArea} />
          </div>
          <div className="acoes">
            <button type="submit">Aplicar</button>
            <a href="/">Limpar</a>
          </div>
        </form>
      </details>

      <p className="resumo">
        {total} {total === 1 ? "vaga" : "vagas"} · {PERIODOS[f.periodo].rotulo.toLowerCase()} · das mais recentes
      </p>

      {vagas.length === 0 ? (
        <p className="vazio">{bancoVazio ? TEXTO.bancoVazio : TEXTO.semResultado}</p>
      ) : (
        <section className="cards">
          {vagas.map((v) => <Card key={v.id} v={v} agora={agora} />)}
        </section>
      )}

      {paginas > 1 && (
        <nav className="paginas">
          {f.pagina > 1 ? <a href={urlDe(f, { pagina: f.pagina - 1 })}>Anterior</a> : <span />}
          <span className="resumo">página {f.pagina} de {paginas}</span>
          {f.pagina < paginas ? <a href={urlDe(f, { pagina: f.pagina + 1 })}>Próxima</a> : <span />}
        </nav>
      )}
    </main>
  );
}
