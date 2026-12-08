---
name: validar-layout-tc
description: Valida localmente (localhost:4200) as telas do VRSuper no padrão "Layout Tela de Consulta — DS 2.0" (códigos TC-xx) e cortes/visibilidade, comparando com o relatório de layout quando a tela está nele. Funciona por task do Jira, pelos arquivos alterados na branch (descobre sozinho quais telas validar), por escopo de qualquer módulo/submenu do menu do sistema ou pelo relatório inteiro; roda um agente validador por código (validador-tc-01 … validador-tc-20, validador-cortes) e consolida APROVADO/REPROVADO/REGRESSAO por tela. Use quando o dev pedir "validar a task X de layout", "validar o que mudei na branch", "quais telas preciso validar", "validar o escopo de Fiscal", "validar TC-04 na tela Y".
argument-hint: "<CHAVE-JIRA> | --diff [--base-git <ref>] | --escopo <menu> | --tudo | --listar-escopos | <tela> <TC-xx...>  [--relatorio <html|json>] [--completo] [--incluir-logica] [--base <url>]"
---

# Validar correção de layout (TC-xx)

Somente leitura no código e no Jira. O único arquivo gravado é o relatório de resultado (passo 7).

- Pasta desta skill (`SKILL_DIR`): `${CLAUDE_PLUGIN_ROOT}/skills/validar-layout-tc`
- Nos arquivos de apoio, `<SKILL_DIR>` chega literal: troque pelo caminho acima e **passe-o no prompt de todo
  agente** como `SKILL_DIR: <caminho>`.

## Modos de uso

| Modo | Exemplo | O que entra no plano |
| ---- | ------- | -------------------- |
| Task | `GEN-1400` (ou várias: `GEN-1400 GEN-1401`) | telas e códigos citados na(s) task(s) — quantos TCs ela trouxer — **mais** as telas que o diff da branch toca e a task não citou (regressão) |
| Diff | `--diff`, `--diff --base-git origin/release` | as telas que os arquivos alterados na branch alcançam (seção "Telas pelo diff") |
| Escopo | `--escopo Fiscal`, `--escopo "Administrativo > Precificação, Estoque"` | telas do **menu do sistema** (`reference/menu.json`) cujo caminho começa com o texto (sem diferenciar maiúsculas e acentos) |
| Tudo | `--tudo` | todas as telas do relatório; com `--completo`, todas as 262 telas do menu |
| Listar | `--listar-escopos` | só imprime os módulos e submenus disponíveis, com a contagem de telas e quantas estão no relatório |
| Manual | `compra-pedido-de-compra TC-04 cortes`, `/fiscal/nota/emissao TC-02` | exatamente o informado (id do relatório, nome do menu ou rota) |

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

### Telas: menu do sistema × relatório

- `reference/menu.json` tem **todas as telas do menu** (262, de todos os módulos: Administrativo, Cadastro, Compra,
  Configuração, Contabilidade, CRM, Estoque, Financeiro, Fiscal, Integração, Logística, Operação, PDV, Tributos,
  Utilitários…), com caminho em pt-BR e en-US, rota, formulário, países e o `id` no relatório quando houver. É gerado
  da árvore de menu do VRMasterAPIUsuario (`scripts/menu/gerar-menu.sh`).
- `reference/achados.json` tem só as telas que o relatório analisou (o Genesis embutido: 54).
- Tela **com** relatório: tem "antes" e pendências (abaixo).
- Tela **sem** relatório: não há "antes". Por padrão roda **todos os TCs ativos** + `validador-cortes` em modo
  varredura, e o veredito diz se ela cumpre o padrão agora (`APROVADO`/`REPROVADO`, com `ANTES: sem relatório`).
- As regras TC são de **tela de consulta**. Tela do menu que não é consulta (formulário, calendário, árvore,
  dashboard) recebe `NAO_APLICA` dos TCs; o `validador-cortes` vale para qualquer tela.
- Para listar escopos: `python3 -I -c "import json,collections;m=json.load(open('<SKILL_DIR>/reference/menu.json'))['telas'];c=collections.Counter(t['menu'].rsplit(' > ',1)[0] if t['menu'].count(' > ')>=1 else t['menu'] for t in m);[print(f'{n:4} {k}') for k,n in sorted(c.items())]"`

### Telas pelo diff (`--diff` e modo Task)

`python3 -I <SKILL_DIR>/scripts/identificar-telas.py --repo <clone> [--base <ref>] --saida <tmp>/telas.json`

- Base padrão: merge-base da branch com `origin/main`. Entram commits da branch, alterações não commitadas e
  arquivos novos.
- O script resolve a árvore de rotas do Angular (`app.routes.ts` → `loadChildren`/`loadComponent`/`component`/
  `children`/`getPageRoutes`) com o parser do TypeScript e sobe o grafo reverso de cada arquivo alterado: imports,
  dono do template/estilo e uso de seletor/pipe nos templates. Chaves de tradução alteradas viram telas pelos
  arquivos que usam a chave. Roda no container do front que monta o clone (ou no node do host). ~7 s.
- Cada tela sai como `VISUAL` (template, estilo, componente, diretiva, pipe ou tradução no caminho) ou
  `só lógica` (só service/model/interface/helper). **Padrão: valida as VISUAIS**; `--incluir-logica` inclui as outras.
- **Impacto amplo** (arquivo compartilhado que alcança mais de 25 telas, ex. `vr-consulta-filter`, base de consulta)
  e **arquivos globais** (`styles.scss`, `angular.json`, `package.json` — atualização da VRUI —, `pages/scss/`):
  não expanda sozinho. Mostre ao dev e ofereça: validar o escopo do módulo da task, uma amostra (as telas do
  relatório com pendência ligada à mudança) ou `--tudo`.
- Arquivo de código sem tela alcançável aparece em `semTela` (service sem uso, teste, código morto): só informe.

### O que é "pendência" (padrão dos modos Escopo e Tudo)

Para cada tela do plano:

- cada TC com status `❌ Fora do padrão`;
- os cortes nas severidades pedidas com `local` = `ok` ou `par` (confirmados no Super local). Os de `local`
  `dad`/`enc`/`nao` entram só com `--completo`.

Tela do relatório sem nenhuma pendência fica fora do plano (com `--completo` ela entra, para checar regressão).
Tela fora do relatório entra sempre no Escopo (é o único jeito de saber se cumpre o padrão).
No relatório Genesis embutido, isso dá 107 TCs fora do padrão (TC-15: 38, TC-11: 23, TC-16: 17, TC-12: 10, TC-17: 7,
TC-04: 5, TC-02: 4, TC-20: 2, TC-08: 1) e 37 cortes Crítica/Alta confirmados em 25 telas. TC-18/19/20 ficaram
"não verificado" em 24 telas (filtro obrigatório ou sem dados): entram com `--completo`.

## Códigos e agentes

Os agentes vêm neste plugin; o `subagent_type` leva o prefixo: `validador-layout-ds2:<agente>`.

| Código | Agente | Área |
| ------ | ------ | ---- |
| TC-01 | `validador-tc-01` | Header — Voltar à esquerda do título |
| TC-02 | `validador-tc-02` | Header — título da página |
| TC-03 | `validador-tc-03` | Header — atalho `+ Novo` |
| TC-04 | `validador-tc-04` | Header — atalhos só de tela; ações de registro no ⋮ |
| TC-05 | `validador-tc-05` | Filtros — até 5 principais |
| TC-07 | `validador-tc-07` | Filtros — botão "Filtros" abre o painel (com mais de 5 filtros) |
| TC-08 | `validador-tc-08` | Filtros — "Filtros salvos" presente e visível |
| TC-09 | `validador-tc-09` | Filtros — "Consultar" no fim, à direita |
| TC-10 | `validador-tc-10` | Filtros Avançados — estrutura do painel |
| TC-11 | `validador-tc-11` | Filtros Avançados — rodapé "Limpar filtros"/"Consultar"; "Salvar como..." só com campo preenchido |
| TC-12 | `validador-tc-12` | Filtros Avançados — ordem dos campos na hierarquia de 9 grupos |
| TC-13 | `validador-tc-13` | Cards totalizadores |
| TC-14 | `validador-tc-14` | Estado inicial vazio |
| TC-15 | `validador-tc-15` | Checkbox de seleção em massa no cabeçalho |
| TC-16 | `validador-tc-16` | Coluna "Ações" com ⋮ em cada linha |
| TC-17 | `validador-tc-17` | Ícones "Ajustar colunas" e "Exportar" acima da tabela |
| TC-18 | `validador-tc-18` | Lazy loading + `X de Y` |
| TC-19 | `validador-tc-19` | Reload ao lado do `X de Y` |
| TC-20 | `validador-tc-20` | Menu da linha abre no hover; destrutivas em vermelho com divisor |
| cortes | `validador-cortes` | Componentes cortados / sumindo (não é TC) |

**Nenhuma regra é desconsiderada.** O relatório Genesis marcou TC-06/07/11/12/15/16/17/20 (e TC-18/19 em árvore)
como "desconsideradas" por engano; o `extrair-achados.py` recupera o status original ("era: …") e todas entram.
**TC-06 não tem validador**: o relatório não traz o texto da regra nem resultado em nenhuma tela. Código TC-06
citado numa task → avise o dev e peça a regra (não invente).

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
     **Task sem nenhum código TC citado** (correção de bug, feature, refatoração que mexe em tela):
     - telas = as citadas no card + as VISUAIS do `identificar-telas.py`;
     - por tela: com relatório → as pendências dele (corrigida sem citar = APROVADO; continua = REPROVADO, registrado
       como pendência aberta, não bloqueia a task); sem relatório → todos os TCs; `validador-cortes` sempre;
     - diff que só alcança telas por lógica (service/model): só `validador-cortes` nas telas citadas no card, ou,
       sem tela citada, diga que não há o que validar de layout e pare;
     - no plano, deixe explícito que os códigos vieram do relatório/diff, não do card, para o dev cortar o que não
       fizer sentido; no resultado, só `REGRESSAO` é motivo para barrar a task.
     **Todo código citado na task roda**, esteja ou não pendente no relatório. Leve para o agente o que a task
     define como esperado (ex.: coluna "Correção" com o texto do título) em `O que se espera para <código>:` —
     isso prevalece sobre o exemplo da regra.
     Task que muda **menu** (caminho, nome do item): o menu vem do VRMasterAPIUsuario (`data-permissions.ts`) e às
     vezes do `vrl-enum` (rota). No local, ele só aparece com a API de Usuário na branch da task; no stag, depois do
     deploy dela. Depois do merge, regere o `menu.json` (`scripts/menu/gerar-menu.sh`).
     Sem Jira: peça telas e códigos ao dev.
     Uma task pode resolver **vários TCs em várias telas**. Monte os pares tela × código assim:
     - se a task associa código e tela ("TC-04 no Pedido de Compra, TC-02 em Grupo Preço"), use os pares dela;
     - se só lista códigos e telas soltos, cruze com o relatório: cada código roda nas telas citadas onde ele está
       pendente; se em nenhuma está pendente, roda em todas as citadas (a task pode estar tratando um achado que o
       relatório não tinha);
     - cortes citados sem detalhe → `validador-cortes` em todas as telas citadas;
     - subtarefas contam como parte da task (somam códigos e telas).
     Depois rode o `identificar-telas.py` (seção "Telas pelo diff"; no stag, pule): telas **VISUAIS** do diff que a
     task não citou entram no plano como **regressão** (`--completo` nelas: todos os TCs ativos + cortes); tela
     citada pela task que o diff **não** alcança vira aviso ("a task cita X, mas nenhum arquivo alterado chega
     nela — correção em outro lugar?").
     Mostre os pares montados no plano (passo 4) para o dev conferir antes de rodar.
   - Diff: rode o `identificar-telas.py`. Em cada tela VISUAL: pendências do relatório + todos os TCs ativos
     (mudou a tela, qualquer regra pode ter quebrado) + `validador-cortes`. Telas "só lógica" só com
     `--incluir-logica`. Impacto amplo/global: pergunte (seção acima).
   - Escopo: filtre as telas do `menu.json` pelo caminho; nas que estão no relatório, calcule as pendências; nas
     que não estão, todos os TCs ativos + cortes em varredura.
   - Tudo: as telas do relatório (pendências); com `--completo`, as 262 do menu.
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
   Para `validador-cortes`, informe também as severidades e se entram os achados `dad`/`enc`. Para tela sem
   relatório, diga `SEM RELATORIO: varredura` e a rota do menu (o agente mede a tela inteira nos 4 zooms).
   **Nunca em paralelo**: todos usam o mesmo navegador do Playwright e redimensionam o viewport.
6. **Gravar o progresso** depois de **cada** chamada de agente (o passo 8 é o mesmo arquivo), para não perder a
   rodada se a sessão cair. Ao retomar uma rodada, leia o arquivo e pule as combinações tela × código que já
   têm veredito diferente de INCONCLUSIVO.
7. **Evidências**: depois de cada agente, copie os screenshots que ele citou de `.playwright-mcp/` do clone para
   `~/validacao-layout/evidencias/` e use esse caminho no relatório.
8. **Relatório de resultado**: `~/validacao-layout/<AAAA-MM-DD>-<task|escopo|tudo>.md`, com:
   - cabeçalho: branch, commit (`git rev-parse --short HEAD`), relatório de origem, modo e filtros;
   - no modo Diff/Task: as telas que o diff alcançou, por arquivo (VISUAL/só lógica), os de impacto amplo e os
     globais;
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
