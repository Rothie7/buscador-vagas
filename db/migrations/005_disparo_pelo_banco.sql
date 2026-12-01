-- 005: o banco dispara a coleta diária às 06:17 de Brasília (AD-30; DOC-05 §2.4).
create extension if not exists pg_cron with schema pg_catalog;
create extension if not exists pg_net with schema extensions;

-- o token fica no Vault do Supabase (nome «github_disparo_token»), gravado à mão, nunca no repositório
select cron.schedule(
    'buscador-coleta-diaria',
    '17 9 * * *',
    $job$
    select net.http_post(
        url := 'https://api.github.com/repos/Rothie7/buscador-vagas/actions/workflows/coletar.yml/dispatches',
        headers := jsonb_build_object(
            'Authorization', 'Bearer ' || (select decrypted_secret from vault.decrypted_secrets where name = 'github_disparo_token'),
            'Accept', 'application/vnd.github+json',
            'User-Agent', 'buscador-agendador',
            'X-GitHub-Api-Version', '2022-11-28'),
        body := jsonb_build_object('ref', 'main')
    );
    $job$
);
