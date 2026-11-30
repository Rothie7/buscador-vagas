// O topo de todas as telas com sessão: a logo do Lavra, o nome e o menu (SP-05 §5.2).
export default function Topo({ links }: { links: { href: string; texto: string }[] }) {
  return (
    <header className="topo">
      <div className="topo-in">
        <a href="/" className="marca">
          <img src="/lavra-logo.png" alt="Lavra" width={45} height={65} />
          <span>
            <strong>Buscador de Vagas</strong>
            <small>Vagas do Rio e remotas, prontas para divulgar</small>
          </span>
        </a>
        <nav>
          {links.map((l) => <a key={l.href} href={l.href}>{l.texto}</a>)}
          <form action="/sair" method="post"><button type="submit" className="link">Sair</button></form>
        </nav>
      </div>
    </header>
  );
}
