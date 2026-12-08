# validador-layout-ds2

Plugin do Claude Code que valida **na máquina do dev** se a correção de uma task de layout do VRSuper
resolveu o que o relatório de validação de layout Genesis apontou.

O relatório separa os problemas por código (`TC-01` … `TC-20`, do documento "Layout Tela de Consulta — DS 2.0")
e por cortes/visibilidade de componentes. Este plugin traz **um agente validador por código TC** (19 — o TC-06 não
tem regra no relatório, ver Agentes) e um para cortes. A skill `validar-layout-tc` lê a task do Jira, escolhe os
agentes e consolida o resultado: APROVADO, REPROVADO, REGRESSAO (estava OK e quebrou), FALSO_POSITIVO,
INCONCLUSIVO ou NAO_APLICA, por tela e código.

**O que a task pede prevalece**: se o card define o resultado esperado (ex.: coluna "Correção" com o título exato,
o novo caminho do menu), o validador julga por ele, não pelo exemplo genérico da regra. Todo código citado no card
roda, esteja ou não pendente no relatório.

**Task sem código TC citado** (bug, feature, refatoração): a skill valida as telas do card e as que o diff alcança com
mudança visual — pendências do relatório nas telas que estão nele, todas as regras nas que não estão, e cortes sempre.
Pendência que continua aberta fica registrada sem barrar a task; só `REGRESSAO` (estava OK e quebrou) barra.

Os agentes só leem: não alteram código, não gravam no Jira e não clicam em ações que gravam dados.

## Requisitos

| O quê | Para quê |
| ----- | -------- |
| Claude Code | rodar o plugin |
| Clone do VRSuper com o front no ar (`docker compose up -d`, `http://localhost:4200`) e as APIs locais | a tela que vai ser validada |
| Playwright MCP | abrir e medir a tela nos zooms 67/80/90/100% |
| MCP do Jira (opcional) | ler a task pela chave; sem ele, informe tela e códigos na mão |
| `git`, `curl`, `python3` | checagens e regerar os dados do relatório |

### Instalar o Playwright MCP (uma vez)

Com Node no host:

```bash
claude mcp add --scope user playwright -- npx @playwright/mcp@latest
```

Sem Node (só Docker; o navegador roda no container e enxerga o `localhost` do host pela rede `host` —
no macOS/Windows ative "Enable host networking" no Docker Desktop):

```bash
claude mcp add --scope user playwright -- docker run -i --rm --init --network host \
  -v vrsuper-playwright-profile:/home/node \
  mcr.microsoft.com/playwright/mcp --user-data-dir /home/node/profile
```

O volume é montado em `/home/node` (não numa subpasta) para nascer com o dono certo; montado em pasta que não
existe na imagem, ele fica com dono `root` e o navegador não abre ("Browser is already in use"). Nesse modo os
screenshots de evidência ficam dentro do volume, não no clone.

No modo Docker o navegador é *headless*: na primeira validação o login local precisa ser feito pela sessão
do Claude (a skill para e pede). Com Node, o navegador abre na tela e você loga nele uma vez; a sessão fica salva.

## Instalar o plugin

No Claude Code:

```
/plugin marketplace add savioar4ujo/validador-layout-ds2
/plugin install validador-layout-ds2@vrsoftbr-validador-layout
```

Reinicie a sessão. Para atualizar: `/plugin marketplace update vrsoftbr-validador-layout` e
`/plugin update validador-layout-ds2`.

Para testar uma alteração local do plugin antes de publicar:

```
/plugin marketplace add ~/caminho/para/validador-layout-ds2
/plugin install validador-layout-ds2@vrsoftbr-validador-layout
```

## Usar

Abra o Claude Code **na raiz do clone do VRSuper**, na branch da correção, com o front no ar:

```
/validador-layout-ds2:validar-layout-tc GEN-1400
/validador-layout-ds2:validar-layout-tc compra-pedido-de-compra TC-04
/validador-layout-ds2:validar-layout-tc --escopo Compra
/validador-layout-ds2:validar-layout-tc --tudo --relatorio ~/Downloads/relatorio-outra-equipe.html
```

Os modos:

| Modo | Exemplo | O que valida |
| ---- | ------- | ------------ |
| Task | `GEN-1400` ou `GEN-1400 GEN-1401` | todos os TCs e telas citados na(s) task(s) — uma task pode trazer vários TCs — **e** as telas que os arquivos alterados alcançam sem a task citar (regressão) |
| Pelo diff | `--diff` | descobre sozinho as telas afetadas pelos arquivos alterados na branch e valida todas as regras nelas |
| Escopo | `--escopo Fiscal`, `--escopo "Administrativo > Precificação, Estoque"` | qualquer módulo ou submenu do **menu do sistema** (262 telas); telas do relatório pelas pendências, as demais por todas as regras |
| Relatório inteiro | `--tudo` | as pendências de todas as telas do relatório (`--completo`: as 262 telas do menu) |
| Listar escopos | `--listar-escopos` | módulos e submenus disponíveis, com quantas telas cada um tem |
| Manual | `compra-pedido-de-compra TC-04 cortes`, `/fiscal/nota/emissao TC-02` | exatamente o informado |

### Quais telas validar (modo `--diff`)

Para saber o que precisa ser validado antes de abrir o PR, sem rodar nada no navegador (ou peça ao Claude
"quais telas preciso validar?"):

```bash
P=$(ls -d ~/.claude/plugins/cache/vrsoftbr-validador-layout/validador-layout-ds2/*/ | sort -V | tail -1)
python3 -I "$P/skills/validar-layout-tc/scripts/identificar-telas.py" --repo .
```

Ele compara a branch com `origin/main` (commits, alterações não commitadas e arquivos novos), resolve as rotas do
Angular e sobe pelos imports, templates, seletores e chaves de tradução até as telas. Saída:

```
Telas afetadas (9: 1 por mudança visual, 8 só por lógica):
  - [VISUAL] Compra > Pedido de Compra [/compra/pedido-compra] — pendências do relatório: TC-04, cortes
  - [só lógica] Estoque > Controle de Validade [/estoque/controle-validade]
  ...
```

- **VISUAL**: o caminho passa por template, estilo, componente ou tradução — é o que a skill valida por padrão.
- **só lógica**: só service/model/helper; entra com `--incluir-logica`.
- **Impacto amplo** (ex.: mexeu no `vr-consulta-filter`, usado em ~300 telas) e **globais** (`styles.scss`,
  `package.json` com atualização da VRUI): a skill não expande sozinha, pergunta se valida o escopo, uma amostra ou tudo.

Precisa do front no ar (o script roda no container dele) ou de `node` + `node_modules` no clone.

Filtros combinam com qualquer modo: `--escopo Compra TC-04 TC-08` valida só esses códigos nas telas de Compra.

**Pendência** = TC marcado `❌ Fora do padrão` e cortes Crítica/Alta confirmados no local. No Genesis: 107 TCs
(TC-15: 38, TC-11: 23, TC-16: 17, TC-12: 10, TC-17: 7, TC-04: 5, TC-02: 4, TC-20: 2, TC-08: 1) e 37 cortes.
`--completo` passa a rodar todos os códigos ativos (pega regressão) e todos os cortes da severidade pedida
(`--severidade Crítica,Alta,Média,Baixa`).

**Telas fora do relatório**: o plugin conhece as 262 telas do menu, de todos os módulos. Tela que o relatório não
analisou é validada do zero (todas as regras + varredura de cortes), sem comparação com "antes".

**Relatório de outra equipe**: `--relatorio ~/Downloads/relatorio-<equipe>.html` (ou o `.json` já extraído) dá às telas
daquele relatório o "antes" e as pendências. O plugin traz embutido o relatório Genesis (Administrativo, Cadastro e Compra).

O resultado vai para `~/validacao-layout/<data>-<task|escopo|tudo>.md`, gravado a cada agente concluído: se a
sessão cair, rode o mesmo comando e ele continua de onde parou. Na conversa aparece só o resumo.

Ou em linguagem natural: "valide a task GEN-1400 de layout", "valide o escopo de Compra".

`--base` muda a URL do front (worktree em outra porta).

O id da tela é o do relatório (ex.: `compra-pedido-de-compra`); também vale o nome da tela ou a rota.
Os agentes rodam um de cada vez, porque compartilham o mesmo navegador.

## Agentes

| Código | Agente | Regra |
| ------ | ------ | ----- |
| TC-01 | `validador-tc-01` | Voltar (seta) à esquerda do título |
| TC-02 | `validador-tc-02` | Título presente e reflete a entidade |
| TC-03 | `validador-tc-03` | Atalho `+ Novo` ao lado do título |
| TC-04 | `validador-tc-04` | Header só com ações de tela; ações de registro no menu ⋮ |
| TC-05 | `validador-tc-05` | Até 5 filtros principais |
| TC-07 | `validador-tc-07` | Botão "Filtros" abre o painel lateral (obrigatório com mais de 5 filtros) |
| TC-08 | `validador-tc-08` | "Filtros salvos" presente e visível |
| TC-09 | `validador-tc-09` | "Consultar" no fim da última linha, à direita |
| TC-10 | `validador-tc-10` | Estrutura do painel de Filtros Avançados |
| TC-11 | `validador-tc-11` | Rodapé fixo "Limpar filtros"/"Consultar"; "Salvar como..." só com campo preenchido |
| TC-12 | `validador-tc-12` | Campos do painel na ordem da hierarquia de 9 grupos |
| TC-13 | `validador-tc-13` | Cards totalizadores (até 6, entre filtros e resultados) |
| TC-14 | `validador-tc-14` | Estado inicial vazio |
| TC-15 | `validador-tc-15` | Checkbox de seleção em massa no cabeçalho |
| TC-16 | `validador-tc-16` | Coluna "Ações" com ⋮ em cada linha |
| TC-17 | `validador-tc-17` | Ícones "Ajustar colunas" e "Exportar" acima da tabela |
| TC-18 | `validador-tc-18` | Carregamento por rolagem e `X de Y` |
| TC-19 | `validador-tc-19` | Reload ao lado do `X de Y` |
| TC-20 | `validador-tc-20` | Menu da linha abre no hover; ações destrutivas em vermelho, com divisor |
| — | `validador-cortes` | Componentes cortados / sumindo / texto truncado |

Todas as regras valem, inclusive TC-18 e TC-19 em grade em árvore. O relatório Genesis marcou algumas como
"desconsideradas" por engano; o extrator recupera o status original e elas entram normalmente.

**TC-06**: o relatório não traz o texto da regra nem resultado em nenhuma tela, então ainda não há validador. Se uma
task citar TC-06, a skill avisa e pede a regra.

**Mudança de menu** (caminho ou nome de item, ex.: "Compra > Pesquisa > Lançamento" virar "Compra > Lançamento"):
o menu vem do VRMasterAPIUsuario, não do VRSuper. Para validar no local, a API de Usuário precisa estar na branch da
task; no stag, depois do deploy dela. O TC-02 confere o menu lateral, a rota nova e o que acontece com a antiga.

## Manutenção

- **Menu mudou** (tela nova, rota nova): regere o catálogo a partir da `origin/main` do VRMasterAPIUsuario, com o
  front do VRSuper no ar:
  `skills/validar-layout-tc/scripts/menu/gerar-menu.sh <clone VRMasterAPIUsuario> <clone VRSuper>`
  (não altera os clones; baixa a versão do `vrl-enum` que a API usa).

- **Relatório novo**: copie o HTML para `skills/validar-layout-tc/reference/relatorio-genesis.html` e regere os dados:
  `python3 -I skills/validar-layout-tc/scripts/extrair-achados.py skills/validar-layout-tc/reference/relatorio-genesis.html skills/validar-layout-tc/reference/achados.json`
- **Regra de um TC mudou**: edite `tools/gerar-agentes.py` e rode `python3 -I tools/gerar-agentes.py`
  (os arquivos de `agents/` são gerados; não edite à mão).
- **Procedimento comum** (zooms, login, segurança, formato da resposta):
  `skills/validar-layout-tc/reference/procedimento-validador.md`.
- Suba a `version` em `.claude-plugin/plugin.json` a cada publicação e valide com `claude plugin validate .`.
