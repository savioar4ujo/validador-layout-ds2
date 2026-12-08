---
name: validar-layout-tc
description: Valida localmente (localhost:4200) as correções de layout do VRSuper contra o relatório de validação de layout (códigos TC-xx do "Layout Tela de Consulta — DS 2.0" e cortes/visibilidade). Funciona por task do Jira, por escopo da equipe (menu/módulo, ex. "Compra") ou pelo relatório inteiro, inclusive com o relatório de outra equipe; roda um agente validador por código (validador-tc-01 … validador-tc-19, validador-cortes) e consolida APROVADO/REPROVADO/REGRESSAO por tela. Use quando o dev pedir "validar a task X de layout", "validar o escopo de Compra", "validar tudo do relatório da minha equipe", "validar TC-04 na tela Y".
argument-hint: "<CHAVE-JIRA> | --escopo <menu> | --tudo | <tela> <TC-xx...>  [--relatorio <html|json>] [--completo] [--base <url>]"
---

# Validar correção de layout (TC-xx)

Somente leitura no código e no Jira. O único arquivo gravado é o relatório de resultado (passo 7).

- Pasta desta skill (`SKILL_DIR`): `${CLAUDE_PLUGIN_ROOT}/skills/validar-layout-tc`
- Nos arquivos de apoio, `<SKILL_DIR>` chega literal: troque pelo caminho acima e **passe-o no prompt de todo
  agente** como `SKILL_DIR: <caminho>`.

## Modos de uso

| Modo | Exemplo | O que entra no plano |
| ---- | ------- | -------------------- |
| Task | `GEN-1400` (ou várias: `GEN-1400 GEN-1401`) | telas e códigos citados na(s) task(s) — quantos TCs ela trouxer |
| Escopo | `--escopo Compra`, `--escopo "Administrativo > Precificação"` | telas cujo `menu` começa com o texto (sem diferenciar maiúsculas e acentos); também aceita lista separada por vírgula |
| Tudo | `--tudo` | todas as telas do relatório |
| Manual | `compra-pedido-de-compra TC-04 cortes` | exatamente o informado |

Os modos podem ser combinados com filtros de código: `--escopo Compra TC-04 TC-08` valida só esses códigos nas
telas de Compra.

Opções:

- `--relatorio <arquivo>`: usa o relatório de **outra equipe** em vez do Genesis embutido. Se for `.html`, gere o
  JSON numa pasta temporária (nunca dentro do plugin):
  `python3 -I <SKILL_DIR>/scripts/extrair-achados.py <arquivo.html> <tmp>/achados.json`
  e passe `ACHADOS: <tmp>/achados.json` a todos os agentes. Se for `.json`, use direto.
- `--completo`: além das pendências, roda **todos** os códigos ativos nas telas do plano (pega regressão em regra
  que estava OK).
- `--severidade Crítica,Alta,Média,Baixa`: severidades de corte a validar. Padrão `Crítica,Alta`.
- `--base <url>`: front em outra porta (worktree, ex. `http://localhost:4201`) ou o **stag**
  (`https://super-stag.vrsoft.com.br`). Padrão `http://localhost:4200`. No stag mede-se o que está publicado, não
  a branch; a pré-checagem pula clone/diff/docker e só confere a sessão; avise isso no relatório.

### O que é "pendência" (padrão dos modos Escopo e Tudo)

Para cada tela do plano:

- cada TC com status `❌ Fora do padrão` e `desconsiderada: false`;
- os cortes nas severidades pedidas com `local` = `ok` ou `par` (confirmados no Super local). Os de `local`
  `dad`/`enc`/`nao` entram só com `--completo`.

Tela sem nenhuma pendência fica fora do plano (com `--completo` ela entra, para checar regressão).
No relatório Genesis embutido, isso dá 10 TCs fora do padrão em 10 telas e 37 cortes Crítica/Alta confirmados em
25 telas.

## Códigos e agentes

Os agentes vêm neste plugin; o `subagent_type` leva o prefixo: `validador-layout-ds2:<agente>`.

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
TC-18 e TC-19 são desconsideradas em telas com `datatable-tree`. Se um relatório novo marcar outra regra como
desconsiderada (`desconsiderada: true`), siga o relatório.

## Fluxo

1. **Pré-checagem do ambiente** (uma vez; pare no primeiro item que falhar e diga como resolver):
   - Sessão no clone do VRSuper: `git rev-parse --show-toplevel` e `test -f angular.json`. Se não for, peça o
     caminho do clone e passe-o aos agentes como `REPO:`.
   - Front no ar: `curl -s -o /dev/null -w '%{http_code}' <base>` = 200. Senão: `docker compose up -d` no clone.
   - Playwright MCP: procure com `ToolSearch` (`playwright browser_navigate`). Sem ele, mostre os comandos de
     instalação do README do plugin (seção Requisitos) e pare.
   - Sessão no front: navegue para `<base>/dashboard`. Caiu em `/login`/`/loginrede` → peça ao dev para logar no
     navegador aberto pelo Playwright e responder "pronto" (não peça nem guarde senha).
   - Veja o idioma da interface do usuário logado e passe-o aos agentes (não troque; procedimento 5b).
   - Mostre a branch e os arquivos de tela no diff: `git branch --show-current` e `git diff --stat main...HEAD`.
     No modo Escopo/Tudo o diff é só informativo: a validação é do estado atual da branch, corrigido por
     qualquer task.
2. **Carregar os achados**: o `achados.json` embutido ou o gerado de `--relatorio`.
3. **Definir as telas e códigos** conforme o modo:
   - Task: carregue `getJiraIssue` do MCP do Jira via `ToolSearch`; leia descrição, critérios e subtarefas;
     extraia `TC-\d{2}`, as telas citadas (nome, menu ou rota) e menção a corte/zoom/datepicker (→ cortes).
     Sem Jira: peça telas e códigos ao dev.
     Uma task pode resolver **vários TCs em várias telas**. Monte os pares tela × código assim:
     - se a task associa código e tela ("TC-04 no Pedido de Compra, TC-02 em Grupo Preço"), use os pares dela;
     - se só lista códigos e telas soltos, cruze com o relatório: cada código roda nas telas citadas onde ele está
       pendente; se em nenhuma está pendente, roda em todas as citadas (a task pode estar tratando um achado que o
       relatório não tinha);
     - cortes citados sem detalhe → `validador-cortes` em todas as telas citadas;
     - subtarefas contam como parte da task (somam códigos e telas).
     Mostre os pares montados no plano (passo 4) para o dev conferir antes de rodar.
   - Escopo/Tudo: filtre as telas pelo `menu` e calcule as pendências (seção acima).
   - Resolva cada tela no `achados.json` por `id`, `titulo`, `menu` ou `url`. Tela fora do relatório: valide pela
     rota informada e diga que não há "antes".
   - Tela com `erro` no relatório (ex.: rota 404): não chama agente; registre como "rota quebrada no relatório" e
     confira só se a rota agora abre (`browser_navigate`).
4. **Montar o plano agrupado por código** (`código → telas`) e mostrar em poucas linhas: quantas telas, quantos
   códigos, quantas chamadas de agente e um tempo estimado (~1–2 min por tela por código). Plano com mais de
   15 chamadas: confirme com o dev antes de começar.
5. **Rodar os validadores em sequência**, um `Agent` por código, com `subagent_type: validador-layout-ds2:<agente>`.
   Mande **no máximo 5 telas por chamada** (lotes maiores estouram o contexto do agente); mais que isso, divida em
   várias chamadas do mesmo agente. Prompt:
   `SKILL_DIR: <caminho>. ACHADOS: <caminho, se não for o embutido>. REPO: <clone>. Base: <url>. Telas: <ids e rotas>. Task: <chave ou "escopo <x>">. O que se espera para <código>: <trecho da task ou "corrigir a pendência do relatório">.`
   Para `validador-cortes`, informe também as severidades e se entram os achados `dad`/`enc`.
   **Nunca em paralelo**: todos usam o mesmo navegador do Playwright e redimensionam o viewport.
6. **Gravar o progresso** depois de **cada** chamada de agente (o passo 8 é o mesmo arquivo), para não perder a
   rodada se a sessão cair. Ao retomar uma rodada, leia o arquivo e pule as combinações tela × código que já
   têm veredito diferente de INCONCLUSIVO.
7. **Evidências**: depois de cada agente, copie os screenshots que ele citou de `.playwright-mcp/` do clone para
   `~/validacao-layout/evidencias/` e use esse caminho no relatório.
8. **Relatório de resultado**: `~/validacao-layout/<AAAA-MM-DD>-<task|escopo|tudo>.md`, com:
   - cabeçalho: branch, commit (`git rev-parse --short HEAD`), relatório de origem, modo e filtros;
   - resumo por veredito (contagem, incluindo FALSO_POSITIVO) e por tela;
   - tabela `Tela | Código | Antes | Veredito | Evidência`, com REGRESSAO e REPROVADO no topo;
   - inconclusivos com o que falta para fechar cada um;
   - observações (correções em componente base que afetam telas fora do escopo).
   Na conversa, mostre só o resumo e o caminho do arquivo.
9. **Jira**: só comente em task se o dev pedir; mostre o texto antes.

## Regras

- Não corrigir nada durante a validação; achou defeito, relata com zoom, seletor e screenshot.
- Não clicar em ação que grava (ver procedimento, seção Segurança).
- Inconclusivo por falta de dado local é resultado válido: diga qual dado falta.
