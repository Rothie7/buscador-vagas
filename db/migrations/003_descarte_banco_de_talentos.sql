-- 003: vaga de banco de talentos fica fora da lista (Renan, 29/11/2026; EF-11).
-- Copiado de documentacao/DOC-05-modelo-fisico.md §2.2.
alter type discard_reason add value if not exists 'banco_de_talentos';
