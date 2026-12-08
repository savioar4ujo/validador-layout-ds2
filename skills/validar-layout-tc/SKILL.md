---
name: validar-layout-tc
description: Valida localmente (localhost:4200) a correção de uma task de layout do VRSuper contra o relatório de validação de layout Genesis (códigos TC-xx do "Layout Tela de Consulta — DS 2.0" e cortes/visibilidade). Lê a task do Jira, identifica telas e códigos TC, roda um agente validador por código (validador-tc-01 … validador-tc-19, validador-cortes) e consolida APROVADO/REPROVADO/REGRESSAO por tela. Use quando o dev pedir "validar a task X de layout", "validar TC-04 na tela Y", "conferir se a correção do relatório Genesis ficou certa".
argument-hint: "<CHAVE-JIRA> | <tela> <TC-xx...> [--completo] [--base http://localhost:4200]"
---

# Validar correção de layout (TC-xx)

Somente leitura: não altera código nem grava no Jira sem pedir.

- Pasta desta skill (`SKILL_DIR`): `${CLAUDE_PLUGIN_ROOT}/skills/validar-layout-tc`
- Nos arquivos de apoio, `<SKILL_DIR>` chega literal: troque pelo caminho acima e **passe-o no prompt de todo
  agente** como `SKILL_DIR: <caminho>`.

## Entradas

- Chave Jira da task (ex.: `GEN-1400`) **ou** pares tela + códigos (ex.: `compra-pedido-de-compra TC-04`).
- `--completo`: além dos códigos citados, roda todos os TCs ativos nas telas tocadas (pega regressão).
- `--base http://localhost:4201`: front em outra porta (worktree). Padrão `http://localhost:4200`.

## Arquivos

- `<SKILL_DIR>/reference/achados.json`: o relatório em dados (54 telas: `id`, `titulo`, `menu`, `url`, `tcs`,
  `cortes`, `notas`). Regerar a partir de um relatório novo (no repositório do plugin, não na cópia instalada):
  `python3 -I skills/validar-layout-tc/scripts/extrair-achados.py <relatorio.html> skills/validar-layout-tc/reference/achados.json`
- `<SKILL_DIR>/reference/relatorio-genesis.html`: relatório original (execução 2026-12-07_1502, stag).
- `<SKILL_DIR>/reference/procedimento-validador.md`: procedimento comum de todos os validadores.
- `<SKILL_DIR>/scripts/medir-corte.js`: medição de corte usada pelos validadores.

## Códigos e agentes

Os agentes vêm neste plugin; o `subagent_type` leva o prefixo do plugin: `validador-layout-ds2:<agente>`.

| Código | Agente | Área |
| ------ | ------ | ---- |
| TC-01 | `validador-tc-01` | Header — Voltar à esquerda do título |
| TC-02 | `validador-tc-02` | Header — título da página |
| TC-03 | `validador-tc-03` | Header — atalho `+ Novo` |
| TC-04 | `validador-tc-04` | Header — atalhos só de tela; ações de registro no ⋮ |
| TC-05 | `validador-tc-05` | Filtros — até 5 principais |
| TC-08 | `validador-tc-08` | Filtros — "Filtros salvos" presente e visível |
| TC-09 | `validador-tc-09` | Filtros — "Consultar" no fim, à direita |
| TC-10 | `validador-tc-10` | Filtros Avançados — estrutura do painel |
| TC-13 | `validador-tc-13` | Cards totalizadores |
| TC-14 | `validador-tc-14` | Estado inicial vazio |
| TC-18 | `validador-tc-18` | Lazy loading + `X de Y` |
| TC-19 | `validador-tc-19` | Reload ao lado do `X de Y` |
| cortes | `validador-cortes` | Componentes cortados / sumindo (não é TC) |

Desconsideradas (alinhadas na documentação do layout, sem agente): TC-06, 07, 11, 12, 15, 16, 17, 20.
TC-18 e TC-19 são desconsideradas em telas com `datatable-tree`.

## Fluxo

1. **Pré-checagem do ambiente** (uma vez, antes de tudo; pare no primeiro item que falhar e diga como resolver):
   - Sessão aberta no clone do VRSuper: `git rev-parse --show-toplevel` e `test -f angular.json`. Se não for,
     peça o caminho do clone e passe-o aos agentes como `REPO:`.
   - Front no ar: `curl -s -o /dev/null -w '%{http_code}' <base>` = 200. Senão: `docker compose up -d` no clone.
   - Playwright MCP: procure com `ToolSearch` (`playwright browser_navigate`). Sem ele, mostre os comandos de
     instalação do README do plugin (seção Requisitos) e pare.
   - Sessão no front: navegue para `<base>/dashboard`. Caiu em `/login`/`/loginrede` → peça ao dev para logar no
     navegador aberto pelo Playwright e responder "pronto" (não peça nem guarde senha).
   - Mostre a branch e os arquivos de tela no diff: `git branch --show-current` e `git diff --stat main...HEAD`.
2. **Ler a task** (se veio chave): carregue `getJiraIssue` do MCP do Jira via `ToolSearch` e leia descrição,
   critérios e subtarefas. Extraia os códigos (`TC-\d{2}`) e as telas citadas (nome, menu ou rota).
   Menção a "corte", "cortado", "some", "zoom", datepicker, "Filtros salvos cortado" → inclui `validador-cortes`.
   Sem MCP do Jira ou sem resposta: peça ao dev as telas e códigos em vez de adivinhar.
3. **Resolver as telas** no `achados.json` por `id`, `titulo`, `menu` ou `url`. Tela fora do relatório: valide pela
   rota que o dev informar e diga que não há "antes".
4. **Montar o plano**: `código → telas`. Padrão: códigos citados (+ `validador-cortes` se citado).
   `--completo`: todos os códigos ativos nas telas tocadas. Mostre o plano em poucas linhas e siga.
   Código desconsiderado citado: não roda, reporta `DESCONSIDERADA`.
5. **Rodar os validadores em sequência**, um `Agent` por código (`subagent_type: validador-layout-ds2:<agente>`),
   com o prompt:
   `SKILL_DIR: <caminho>. REPO: <clone>. Base: <url>. Telas: <ids e rotas>. Task: <chave ou "nenhuma">. O que a task prometeu para <código>: <trecho>.`
   **Nunca em paralelo**: todos usam o mesmo navegador do Playwright e redimensionam o viewport.
6. **Consolidar** numa tabela `Tela | Código | Antes | Veredito | Evidência`, com REGRESSAO e REPROVADO no topo,
   seguida das observações (telas irmãs afetadas por correção em componente base, inconclusivos e o que falta
   para fechá-los). Se tudo do escopo ficou APROVADO, diga isso em uma linha.
7. **Jira**: só comente na task se o dev pedir; mostre o texto antes.

## Regras

- Não corrigir nada durante a validação; achou defeito, relata com zoom, seletor e screenshot.
- Não clicar em ação que grava (ver procedimento, seção Segurança).
- Inconclusivo por falta de dado local é resultado válido: diga qual dado falta.
