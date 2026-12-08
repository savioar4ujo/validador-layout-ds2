# validador-layout-ds2

Plugin do Claude Code que valida **na máquina do dev** se a correção de uma task de layout do VRSuper
resolveu o que o relatório de validação de layout Genesis apontou.

O relatório separa os problemas por código (`TC-01` … `TC-20`, do documento "Layout Tela de Consulta — DS 2.0")
e por cortes/visibilidade de componentes. Este plugin traz **um agente validador por código TC ativo** e um para
cortes. A skill `validar-layout-tc` lê a task do Jira, escolhe os agentes e consolida o resultado:
APROVADO, REPROVADO, REGRESSAO (estava OK e quebrou), INCONCLUSIVO ou NAO_APLICA, por tela e código.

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
| Task | `GEN-1400` ou `GEN-1400 GEN-1401` | todos os TCs e telas citados na(s) task(s) — uma task pode trazer vários TCs |
| Escopo da equipe | `--escopo Compra`, `--escopo "Administrativo > Precificação, Cadastro"` | as pendências de todas as telas daquele menu |
| Relatório inteiro | `--tudo` | as pendências de todas as telas do relatório |
| Manual | `compra-pedido-de-compra TC-04 cortes` | exatamente o informado |

Filtros combinam com qualquer modo: `--escopo Compra TC-04 TC-08` valida só esses códigos nas telas de Compra.

**Pendência** = TC marcado `❌ Fora do padrão` (não desconsiderado) e cortes Crítica/Alta confirmados no local.
`--completo` passa a rodar todos os códigos ativos (pega regressão) e todos os cortes da severidade pedida
(`--severidade Crítica,Alta,Média,Baixa`).

**Relatório de outra equipe**: `--relatorio ~/Downloads/relatorio-<equipe>.html` (ou o `.json` já extraído).
O plugin traz embutido o relatório Genesis (Administrativo, Cadastro e Compra).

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
| TC-08 | `validador-tc-08` | "Filtros salvos" presente e visível |
| TC-09 | `validador-tc-09` | "Consultar" no fim da última linha, à direita |
| TC-10 | `validador-tc-10` | Estrutura do painel de Filtros Avançados |
| TC-13 | `validador-tc-13` | Cards totalizadores (até 6, entre filtros e resultados) |
| TC-14 | `validador-tc-14` | Estado inicial vazio |
| TC-18 | `validador-tc-18` | Carregamento por rolagem e `X de Y` |
| TC-19 | `validador-tc-19` | Reload ao lado do `X de Y` |
| — | `validador-cortes` | Componentes cortados / sumindo / texto truncado |

Sem agente por estarem desconsiderados (alinhados na documentação do layout): TC-06, 07, 11, 12, 15, 16, 17 e 20.
TC-18 e TC-19 são desconsiderados em telas com árvore (`datatable-tree`).

## Manutenção

- **Relatório novo**: copie o HTML para `skills/validar-layout-tc/reference/relatorio-genesis.html` e regere os dados:
  `python3 -I skills/validar-layout-tc/scripts/extrair-achados.py skills/validar-layout-tc/reference/relatorio-genesis.html skills/validar-layout-tc/reference/achados.json`
- **Regra de um TC mudou**: edite `tools/gerar-agentes.py` e rode `python3 -I tools/gerar-agentes.py`
  (os arquivos de `agents/` são gerados; não edite à mão).
- **Procedimento comum** (zooms, login, segurança, formato da resposta):
  `skills/validar-layout-tc/reference/procedimento-validador.md`.
- Suba a `version` em `.claude-plugin/plugin.json` a cada publicação e valide com `claude plugin validate .`.
