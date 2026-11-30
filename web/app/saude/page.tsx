// Saúde, só do Renan (SP-05 §6).
import { lerSaude } from "@/lib/dados";
import { classificacaoParada, corDaFonte, duracaoDaRodada, semRodada36h, type Passagem } from "@/lib/saude";
import { exigirMantenedor } from "@/lib/sessao";
import { FONTES, TEXTO } from "@/lib/textos";
import Topo from "../Topo";

export const dynamic = "force-dynamic";

const quando = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("pt-BR", { timeZone: "America/Sao_Paulo", dateStyle: "short", timeStyle: "short" }) : "-";
const COR_DO_STATUS: Record<string, string> = { ok: "verde", erro: "vermelho", bloqueado: "vermelho", rodando: "amarelo", pulada: "cinza" };

export default async function SaudePage() {
  await exigirMantenedor();
  const agora = new Date();
  const s = await lerSaude(agora);
  const ultimoLote = s.passagens[0]?.batch_id;
  const rodada = duracaoDaRodada(s.passagens.filter((p) => p.batch_id === ultimoLote));
  const porFonte = new Map<string, Passagem[]>();
  s.passagens.forEach((p) => porFonte.set(p.source, [...(porFonte.get(p.source) ?? []), p]));
  const mb = s.bancoBytes === null ? null : s.bancoBytes / 1024 / 1024;

  return (
    <>
    <Topo links={[{ href: "/", texto: "Vagas" }]} />
    <main className="conteudo">
      <div className="cabeca"><div><h1>Saúde</h1><p>Como está a coleta, só para o Renan</p></div></div>

      {semRodada36h(s.passagens[0]?.started_at ?? null, agora) && <p className="faixa">{TEXTO.semRodada36h}</p>}
      {classificacaoParada(s.classificacao.pendente_mais_antiga, agora) && <p className="faixa">{TEXTO.classificacaoParada}</p>}

      <section className="blocos">
        <div className="bloco">
          <h2>Última rodada</h2>
          {rodada ? (
            <p>{quando(rodada.inicio)}<br />duração {rodada.segundos === null ? "em andamento" : `${Math.round(rodada.segundos / 60)} min`}</p>
          ) : <p>nenhuma</p>}
        </div>
        <div className="bloco">
          <h2>Classificação</h2>
          <p>{s.classificacao.pendentes} vagas esperando<br />última: {quando(s.classificacao.ultima_classificacao)}</p>
        </div>
        <div className="bloco">
          <h2>Banco</h2>
          <p>{mb === null ? "-" : `${mb.toFixed(1)} MB de 500 MB (${((mb / 500) * 100).toFixed(1)}%)`}</p>
        </div>
        <div className="bloco">
          <h2>Vagas</h2>
          <p>
            {s.vagas.total} no total · {s.vagas.novas24h} novas em 24 h<br />
            descartes em 24 h: {Object.entries(s.vagas.descartes24h).filter(([, n]) => n > 0)
              .map(([m, n]) => `${m.replaceAll("_", " ")} ${n}`).join(" · ") || "nenhum"}
          </p>
        </div>
      </section>

      <div className="tabela"><table>
        <thead>
          <tr><th>Fonte</th><th>Última passagem</th><th>Lidas</th><th>Novas</th><th>Buscas com erro</th><th>Últimas 7</th></tr>
        </thead>
        <tbody>
          {[...porFonte.entries()].map(([fonte, ps]) => {
            const u = ps[0];
            const cor = corDaFonte(ps, agora);
            return (
              <tr key={fonte}>
                <td>{FONTES[fonte] ?? fonte} <span className={`cor ${cor}`}>{cor}</span></td>
                <td>
                  {u.status} · {quando(u.started_at)}
                  {u.error && <div className="erro-texto">{u.error}</div>}
                </td>
                <td>{u.jobs_read}</td>
                <td>{u.jobs_new}</td>
                <td>{u.queries_failed}</td>
                <td className="historico">
                  {ps.slice(0, 7).map((p) => (
                    <span key={p.id} title={`${p.status} ${quando(p.started_at)}`}
                      style={{ background: `var(--${COR_DO_STATUS[p.status] ?? "cinza"})` }} />
                  ))}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table></div>
    </main>
    </>
  );
}
