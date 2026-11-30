// E-mail fora da lista que chegou a ter sessão: a frase e nenhum dado (SP-05 CQ-SP05-02).
import { TEXTO } from "@/lib/textos";

export default function SemAcesso() {
  return (
    <main>
      <div className="entrar">
        <img src="/lavra-logo.png" alt="Lavra" width={50} height={72} />
        <h1>{TEXTO.titulo}</h1>
        <p>{TEXTO.semAcesso}</p>
        <form action="/sair" method="post">
          <button type="submit" className="secundario">Sair</button>
        </form>
      </div>
    </main>
  );
}
