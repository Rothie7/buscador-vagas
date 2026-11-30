// Gera lib/regioes.json a partir de config/regioes-rj.yaml (SP-05 §4.1: as opções do filtro de região).
// Roda antes do dev e do build; assim o site e a normalização usam a mesma lista.
import { readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";
import { load } from "js-yaml";

const here = dirname(fileURLToPath(import.meta.url));
const src = join(here, "..", "..", "config", "regioes-rj.yaml");
const data = load(readFileSync(src, "utf8"));
const nomes = data.regioes.map((r) => r.nome);
if (!nomes.includes("Não identificada")) nomes.push("Não identificada");
writeFileSync(join(here, "..", "lib", "regioes.json"), JSON.stringify(nomes, null, 1) + "\n");
console.log(`regioes.json: ${nomes.length} região(ões)`);
