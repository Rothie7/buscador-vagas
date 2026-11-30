// Valores fechados e o texto de cada um no site (DOC-03 §3; SP-05 §4 e §7).

export const AREAS = [
  "Tecnologia", "Logística", "Transporte", "Serviços gerais", "Educação", "Saúde", "Administrativo",
  "Financeiro e contábil", "Comercial e vendas", "Atendimento", "Marketing e comunicação", "Recursos humanos",
  "Engenharia", "Indústria e produção", "Construção civil", "Alimentação e hotelaria", "Varejo", "Jurídico", "Outras",
] as const;

export const MODALIDADES: Record<string, string> = {
  remoto: "Remoto",
  presencial: "Presencial",
  hibrido: "Híbrido",
  nao_informada: "Não informada",
};

/** no card, a modalidade não informada aparece por extenso (SP-05 CQ-SP05-09) */
export const MODALIDADE_NO_CARD: Record<string, string> = {
  ...MODALIDADES,
  nao_informada: "Modalidade não informada",
};

export const CONTRATOS: Record<string, string> = {
  clt: "CLT",
  pj: "PJ",
  estagio: "Estágio",
  aprendiz: "Jovem aprendiz",
  temporario: "Temporário",
  autonomo: "Autônomo",
  cooperado: "Cooperado",
  nao_informado: "Não informado",
};

export const SENIORIDADES: Record<string, string> = {
  estagio: "Estágio",
  junior: "Júnior",
  pleno: "Pleno",
  senior: "Sênior",
  especialista: "Especialista",
  lideranca: "Liderança",
};

export const PERIODOS_SALARIO: Record<string, string> = { mes: "por mês", hora: "por hora", dia: "por dia", ano: "por ano" };

export const PERIODOS: Record<string, { rotulo: string; horas: number }> = {
  "24h": { rotulo: "Últimas 24 horas", horas: 24 },
  "7d": { rotulo: "Últimos 7 dias", horas: 24 * 7 },
  "30d": { rotulo: "Últimos 30 dias", horas: 24 * 30 },
};

export const FONTES: Record<string, string> = {
  gupy: "Gupy", adzuna: "Adzuna", jooble: "Jooble", indeed: "Indeed", catho: "Catho",
  infojobs: "InfoJobs", solides: "Sólides", linkedin: "LinkedIn", teste: "Teste",
};

export const TEXTO = {
  titulo: "Buscador de Vagas",
  campoEmail: "E-mail",
  botaoEntrar: "Enviar link de acesso",
  depoisDeEnviar: "Se este e-mail tiver acesso, o link chega em alguns minutos. Confira também o spam.",
  linkInvalido: "Este link não vale mais. Peça outro.",
  semAcesso: "Este e-mail não tem acesso.",
  semResultado: "Nenhuma vaga com esses filtros. Tente outro período ou mais regiões.",
  bancoVazio: "Ainda não há vagas. A primeira busca roda no próximo horário agendado.",
  semRodada36h: "Nenhuma rodada nas últimas 36 horas. Confira se o agendamento do GitHub Actions foi desligado.",
  classificacaoParada:
    "A classificação das vagas está parada: há vagas coletadas há mais de 36 horas que não chegaram à lista.",
  verVaga: "Ver vaga",
} as const;
