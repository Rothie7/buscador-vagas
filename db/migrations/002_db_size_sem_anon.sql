-- 002: o Supabase concede EXECUTE em toda função nova de public a anon e authenticated
-- (privilégios padrão do projeto); o "revoke ... from public" da 001 não tira essas concessões.
-- Achado pelo teste de CQ-05-09 em 29/11/2026. Copiado de documentacao/DOC-05-modelo-fisico.md §2.1.
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        revoke execute on function db_size_bytes() from anon, authenticated;
    end if;
end $$;
