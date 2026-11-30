-- 004: números da classificação para a página de saúde (SP-05 §6).
-- Copiado de documentacao/DOC-05-modelo-fisico.md §2.3.
create function saude_classificacao()
    returns table (pendentes bigint, pendente_mais_antiga timestamptz, ultima_classificacao timestamptz)
    language sql stable security definer set search_path = public
    as $$
        select count(*) filter (where normalized_at is null or normalized_at < last_seen_at),
               min(last_seen_at) filter (where normalized_at is null or normalized_at < last_seen_at),
               max(normalized_at)
          from raw_jobs
    $$;

revoke execute on function saude_classificacao() from public;
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'anon') then
        revoke execute on function saude_classificacao() from anon, authenticated;
    end if;
    if exists (select 1 from pg_roles where rolname = 'service_role') then
        grant execute on function saude_classificacao() to service_role;
    end if;
end $$;
