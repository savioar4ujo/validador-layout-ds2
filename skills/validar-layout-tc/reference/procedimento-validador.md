# Procedimento comum dos validadores de layout (TC-xx e cortes)

`<SKILL_DIR>` = pasta da skill `validar-layout-tc` dentro do plugin (vem no prompt como `SKILL_DIR:`).

Todo agente `validador-tc-*` e o `validador-cortes` seguem este procedimento. A regra
específica do código está no próprio agente; aqui ficam ambiente, medição e formato da
resposta, para que todos meçam da mesma forma que o relatório original.

## Entradas que o agente recebe

- `ACHADOS` (opcional): caminho de um `achados.json` gerado de outro relatório.
- `tela`: id da tela no `achados.json` (ex.: `compra-pedido-de-compra`) **ou** a rota local
  (ex.: `/compra/pedido-compra/consulta`).
- `task` (opcional): chave Jira da correção, para ler o que foi prometido.
- `base` (opcional): URL do front. Padrão `http://localhost:4200`. Pode ser o stag
  (`https://super-stag.vrsoft.com.br`): aí se mede o que está **publicado**, não a branch local, e o passo 3
  (docker/curl do front local) não se aplica — o orquestrador já checou a sessão.

## 1. Ler o "antes"

1. Abra o arquivo de achados: o caminho que vier no prompt como `ACHADOS:` (relatório de outra equipe);
   se não vier, `<SKILL_DIR>/reference/achados.json` e localize a tela pelo `id`
   ou pelo `url` (o `url` do relatório é o caminho do stag; o mesmo caminho vale no local).
2. Anote, para o seu código: `status`, `regra` e `evidencia`.
3. **Tela fora do relatório** (nenhum `id` em `achados.json`; vem pela rota do menu, `<SKILL_DIR>/reference/menu.json`):
   não há "antes". Escreva `ANTES: sem relatório` e julgue só pela regra: cumpre → `APROVADO`, não cumpre →
   `REPROVADO` (nunca `REGRESSAO`, que exige um "antes" OK).
4. **Tela que não é de consulta** (sem barra de filtros + grade de resultados: formulário de cadastro, calendário,
   árvore, dashboard, tela de parâmetros): os TCs não se aplicam → `NAO_APLICA` com o motivo. A rota do menu pode
   cair na consulta (`/<rota>/consulta`) por redirecionamento: julgue a tela onde ela cair.
5. **O que a task pede prevalece.** Se o prompt traz o resultado esperado pela task (ex.: o texto exato do título, o
   novo caminho do menu, onde os ícones devem ficar), ele é o critério do veredito, mesmo que difira do exemplo da
   regra. Sem task, vale a regra.
6. Todos os TCs valem, inclusive em grade em árvore (`datatable-tree`). O relatório Genesis marcou algumas regras
   como "desconsideradas" por engano; o `achados.json` já traz o status original delas.

## 2. Ler o que mudou no código (estático, rápido)

- `git diff --stat main...HEAD` (rodando na raiz do clone do VRSuper — o diretório da sessão; se a sessão não estiver no VRSuper, o caminho vem no prompt como `REPO:`) e o diff dos arquivos da tela.
  Ache o componente pela rota (`src/app/pages/**/<feature>/*routing*` ou `getPageRoutes`).
- Isso serve para apontar **onde** a correção foi feita e se ela é genérica (ex.: mexeu no
  `vr-consulta-filter`/`BaseConsultaComponent`, o que afeta todas as consultas) — nesse caso,
  registre no relatório que a validação vale também para as outras telas que usam a base.
- O código **não decide** o veredito; o navegador decide.

## 3. Ambiente local

- Não rode `npm`/`ng` no host. O front sobe no container (`docker compose up`).
- Verifique se o front responde: `curl -s -o /dev/null -w '%{http_code}' http://localhost:4200`.
  Se não for 200, responda `INCONCLUSIVO — front local fora do ar` e pare.
- Use o Playwright MCP do dev. O nome das ferramentas depende de como ele foi instalado:
  `mcp__playwright__browser_*` (o mais comum) ou `mcp__plugin_<plugin>_playwright__browser_*`.
  Carregue os schemas com `ToolSearch` (consulta `playwright browser_navigate browser_resize browser_evaluate`).
  Sem nenhuma ferramenta de Playwright → `INCONCLUSIVO — Playwright MCP não instalado (ver README do plugin)`.
- **Login**: use a sessão já salva no perfil do Playwright. Se a navegação cair em `/login`
  ou `/loginrede`, **não** tente senha: responda `INCONCLUSIVO — sessão local expirada,
  faça login em http://localhost:4200 no navegador do Playwright` e pare.
  401 em tudo depois do login = Kong local sem `cookie_names=vrsuper_session` (ARQ-176):
  reporte, não conserte.
- **Um navegador para todos**: os validadores rodam em sequência, nunca em paralelo
  (o redimensionamento é do navegador inteiro). Não feche o navegador ao terminar.

## 4. Zooms (mesmos do relatório)

Resolução mínima 1366x768. O relatório simula o zoom do navegador pelo viewport CSS:

| Zoom | Viewport (`browser_resize`) |
| ---- | --------------------------- |
| 67%  | 2039 x 945                  |
| 80%  | 1708 x 791                  |
| 90%  | 1518 x 703                  |
| 100% | 1366 x 633                  |

Depois de cada `browser_resize`, espere ~800 ms (o datatable recalcula colunas) antes de medir.
Valide em **todos os quatro** quando a regra for visual; o defeito costuma aparecer só em 90%/100%.

## 5. Medição

- Estrutura e textos: `browser_snapshot` (acessibilidade) e `browser_evaluate`.
- Corte/visibilidade: use `<SKILL_DIR>/scripts/medir-corte.js` (leia o arquivo, troque `__SELETOR__` e
  `__TEXTO__` e passe o conteúdo inteiro como `function` do `browser_evaluate`). **Não reescreva a medição**
  (nem por `getBoundingClientRect` solto): o script é o critério do relatório e é o que torna antes e depois
  comparáveis. Ele devolve,
  por elemento, `%` cortado, px perdidos e o ancestral que corta — o mesmo critério do relatório.
- Screenshot como evidência: `browser_take_screenshot` com `filename` **relativo**
  `.playwright-mcp/validacao-<tela>-<codigo>-<zoom>.png`. O Playwright MCP só grava dentro do diretório da
  sessão (caminho absoluto fora dele é recusado) e `.playwright-mcp/` não entra no git. Tire pelo menos um da
  falha mais grave de cada tela, **no zoom em que ela aparece**. Informe o caminho devolvido.

## 5b. Idioma da interface

O relatório foi gerado em pt-BR; o usuário logado pode estar em outro idioma (veja o `lang` do `<html>` ou um
rótulo conhecido). **Não troque o idioma** (é preferência gravada na conta). Prefira o `seletor` do achado; para
texto, ache o equivalente nas chaves de `src/assets/translations-i18n/frontend/` do clone (pt-BR → en-US/es).
Datas mudam de formato (`31/12/2026` × `12/31/2026`) e, com isso, de largura: diferença de poucos % num corte
de data entre idiomas não é regressão por si só.

## 5c. O que não é defeito

- **"fechar notificação" que some**: é o X de um toast transitório. Sem toast aberto → `FALSO_POSITIVO`.
  Com toast aberto e o X 0% cortado → OK.
- **Chave i18n crua em atributo de `vrc-button`** (`BUTTONS.FINALIZAR` em `tooltip`/`aria-*`): o componente traduz
  internamente. Só é defeito se o **texto exibido** no tooltip (hover) aparecer cru.
- **Menu lateral global** (`sidebar-menu`) cortado com rolagem própria: não pertence à tela.
- **Mesmo defeito em outro zoom** (ex.: o datepicker cortado a 90% também corta 7–10% a 80%/100%): é o mesmo
  achado, não `REGRESSAO`; registre em OBSERVACOES. `REGRESSAO` é controle/regra que estava OK e quebrou.

## 6. Segurança

Vale em dobro no stag (ambiente compartilhado). Nunca clique em ação que grava ou processa: Salvar, Finalizar, Estornar, Cancelar pedido,
Excluir/Remover, Inativar/Ativar, Importar, Enviar, Baixar em lote, Alterar Comprador,
Importar Feriados (dispara POST direto). Para conferir um atalho desses, use hover/tooltip
e o código. Abrir modal de cadastro/consulta e fechar sem salvar é permitido.

## 7. Resposta (formato fixo — o orquestrador lê isto)

```
VEREDITO: APROVADO | REPROVADO | REGRESSAO | FALSO_POSITIVO | INCONCLUSIVO | NAO_APLICA
TELA: <id> (<rota local>)
CODIGO: TC-xx | CORTES
ANTES (relatório): <status + evidência resumida>
DEPOIS (local): <o que foi observado, por zoom quando visual>
CODIGO ALTERADO: <arquivos relevantes do diff, ou "nenhum arquivo da tela no diff">
EVIDENCIAS: <caminhos dos screenshots>
OBSERVACOES: <efeitos colaterais, telas irmãs afetadas, dúvidas>
```

- `APROVADO`: estava fora do padrão (ou alvo da task) e agora cumpre a regra em todos os zooms.
- `REPROVADO`: estava fora e continua fora (diga em que zoom/onde).
- `REGRESSAO`: estava OK no relatório e agora está fora — sempre relate, mesmo fora do escopo.
- `FALSO_POSITIVO`: o achado do relatório não é defeito (ver 5c). Não use `APROVADO` para isso.
- `NAO_APLICA`: a regra não se aplica à tela (justifique com a regra, ex.: sem '+ Novo' em relatório).
- `INCONCLUSIVO`: não foi possível ver (ambiente, sessão, filtro obrigatório sem dado local,
  tabela vazia no local). Diga exatamente o que faltou.

Com várias telas no mesmo pedido, valide uma por vez e devolva um bloco por tela, na ordem recebida.
Não pare na primeira reprovada.

Responda em português, curto, sem inventar: se não viu, é `INCONCLUSIVO`.
