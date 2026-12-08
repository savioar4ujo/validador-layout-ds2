import pathlib
OUT = pathlib.Path(__file__).resolve().parent.parent / 'agents'

AG = {
'TC-01': ('Header', 'Botão Voltar (seta) posicionado à esquerda do título.',
'''- No `vrc-page-layout`, o botão de voltar (seta/chevron) existe, está **à esquerda** do título na mesma linha
  (compare `getBoundingClientRect().right` do botão com o `left` do título) e fica 100% visível nos 4 zooms.
- Clicar nele volta para a tela anterior (navegação é segura). Em consulta aberta direto pela URL, basta não quebrar
  (não pode ficar "morto": confira que dispara navegação ou `navButtonBackEvent`).
- Tem nome acessível (`aria-label`/tooltip "Voltar").''',
'''- Seta à direita do título, dentro de outro bloco, ou só visível em alguns zooms → REPROVADO.
- Telas com abas no header (ex.: Arredondamento e Intervalo) também precisam da seta antes das abas.'''),

'TC-02': ('Header', "Título da página presente e reflete a entidade consultada (ex.: 'Consulta de Produtos').",
'''- **Se a task define o texto esperado** (ex.: coluna "Correção": `Consulta de Família Fornecedor`), ele é o
  critério, letra por letra (no idioma pt-BR; nos outros idiomas, confira que a chave foi traduzida). Não aplique
  por cima a sua ideia de padrão.
- Sem texto definido pela task: o título existe no header e reflete a entidade do menu; consulta de cadastro segue
  `Consulta de <Entidade>` (com "de"); relatórios/análises mantêm o nome do menu (`Sugestão de Compra`).
- Título genérico que não identifica a tela (ex.: "Consulta de Pesquisa" no item "Lançamento") → REPROVADO, salvo se
  a task disser outra coisa.
- **Task que muda o caminho do menu** (ex.: "Compra > Pesquisa > Lançamento passa a ser Compra > Lançamento"):
  confira no menu lateral (abra o módulo e leia os itens; o menu vem do VRMasterAPIUsuario, não do VRSuper), abra a
  rota pelo item novo e diga o que acontece com a rota antiga (redireciona, 404 ou continua). Se o título da tela não
  foi definido pela task, só informe o título encontrado.
- `document.title` (aba do navegador) não contém `[object Object]`, `undefined` nem chave i18n crua.
- Se a correção trocou chave/valor de tradução, confira os 3 locales em
  `src/assets/translations-i18n/frontend/*.json` (pt-BR, es, en) com `grep`: a chave nova existe nos três.
- Em telas com abas no lugar do título (Arredondamento e Intervalo), exige-se um título visível e nenhuma aba truncada
  (texto com reticências) nos 4 zooms.''',
'''- Título traduzido só em pt-BR, ou chave crua aparecendo em es/en → REPROVADO.
- Mudar o título não pode mudar o `breadcrumb`/rota: confira que a rota continua a mesma do relatório.'''),

'TC-03': ('Header', "Atalho '+ Novo' presente ao lado do título (único atalho fixo; depende de permissão).",
'''- Telas de consulta de cadastro têm o botão `+` (nome acessível "Adicionar") imediatamente à direita do título.
- Clicar abre a tela/modal de cadastro correspondente (abrir é seguro; feche/volte sem salvar).
- Relatórios, análises e consultas sem inclusão: o `+` **não** deve existir → `NAO_APLICA` quando ausente,
  `REPROVADO` se apareceu um `+` que não leva a lugar nenhum.''',
'''- O usuário local pode não ter permissão de inclusão; se o `+` sumiu e o relatório dizia OK, confira a permissão
  do usuário antes de chamar de REGRESSAO (diga isso no INCONCLUSIVO).'''),

'TC-04': ('Header', 'Atalhos do header são ações de tela (abrem outra tela/modal), posicionados ao lado do título; ações sobre registros ficam no menu ⋮ da linha.',
'''- Liste todos os botões do header (snapshot): cada um precisa **abrir outra tela ou modal** sem depender de seleção
  (ex.: `+`, Configuração de Balança, Comparativo).
- Ações sobre registros (Finalizar, Estornar, Cancelar, Baixar, Administração de Preço, Alterar Comprador) **não**
  podem estar no header. Devem estar no menu ⋮ da linha (hover no ⋮) e/ou na barra de ações em lote que aparece
  só com seleção.
- Confirme que a ação removida do header **continua acessível** no novo lugar (hover/abrir o menu, sem clicar na ação).
  Sumir de vez → REPROVADO (perda de funcionalidade).
- Atalho que executa processamento direto (ex.: "Importar Feriados" faz POST sem confirmação) não é ação de tela:
  ou vira ação que abre modal/confirmação, ou sai do header. Valide pelo código (o handler abre modal/`VrcModalService`?)
  — **não clique** para testar.''',
'''- Para ver o menu ⋮ é preciso ter linhas: consulte com filtros vazios ou mínimos. Sem dados locais → INCONCLUSIVO
  para a parte "continua acessível", mas o header ainda pode ser julgado.
- Nunca clique em Finalizar/Estornar/Cancelar/Baixar/Alterar Comprador/Importar.'''),

'TC-05': ('Filtros', 'No máximo 5 filtros principais exibidos na tela.',
'''- Conte os campos de filtro visíveis na barra principal (fora do painel de Filtros Avançados). Máximo 5.
- Os que excedem devem estar no painel "Filtros avançados" (botão "Filtros").
- Filtro obrigatório (`*`) continua na barra principal, não no painel.''',
'''- Checkbox na barra principal conta como filtro.
- Se a correção moveu filtros, rode também a lógica do TC-09 (Consultar no fim da linha) e cite no OBSERVACOES.'''),

'TC-07': ('Filtros', "Botão 'Filtros' presente, abrindo painel lateral de Filtros Avançados.",
'''- Conte os filtros da tela (barra principal + os que a tela tem fora dela). Com **mais de 5**, é obrigatório o botão
  "Filtros" na barra, e ele abre o painel lateral "Filtros avançados" (abrir é seguro).
- Com 5 ou menos filtros e sem botão → NAO_APLICA. Com 5 ou menos e com botão, ele precisa abrir o painel (não pode
  ser botão morto).
- O botão fica visível nos 4 zooms (meça com o medir-corte.js).''',
'''- Filtro escondido em outro lugar (aba, acordeão) conta para o total.'''),

'TC-11': ('Filtros Avançados', "Rodapé fixo com 'Limpar filtros' e 'Consultar'; 'Salvar como...' oculto enquanto nenhum campo foi preenchido.",
'''- Só com painel de Filtros Avançados; sem painel → NAO_APLICA.
- Abra o painel. O rodapé fica fixo (role o conteúdo do painel e veja que o rodapé não se move) com os botões
  **"Limpar filtros"** e **"Consultar"** (rótulos exatos; no relatório estavam "Limpar" e "Aplicar" → REPROVADO).
- "Salvar como..." não aparece com o painel vazio; preencha um campo (digitar num campo de texto é seguro, não
  confirme nada) e veja se ele aparece. Limpe o campo ao terminar.''',
'''- O rodapé vem do `vr-consulta-filter`/VRUI: correção no componente vale para todas as consultas; diga isso em
  OBSERVACOES. Na interface em inglês, compare pelas chaves de tradução.'''),

'TC-12': ('Filtros Avançados', 'Campos do painel seguem a hierarquia de 9 grupos.',
'''- Só com painel de Filtros Avançados; sem painel → NAO_APLICA.
- Liste os campos do painel na ordem exibida e classifique cada um nos grupos (os do relatório):
  1 Identidade do registro (código, número, nº pedido/cotação, código externo) · 2 Loja/empresa (inferido do
  relatório: "Loja [2]") · 3 Temporal (períodos, datas; data genérica antes da específica) · 4 Classificação
  (tipos, consulta, exibição) · 5 Status/situação · 6 Pessoas/entidades (fornecedor, comprador, cliente, operador,
  representante, transportador) · 7 Produto/item (produto, mercadológico, marca, família, embalagem, descrição) ·
  8 (não identificado no relatório) · 9 Fiscal/técnico (NCM, regra fiscal, PIS/COFINS).
- A ordem dos grupos precisa ser crescente. Campo fora de ordem → REPROVADO, citando "X (grupo a) depois de Y (grupo b)".
- Campo sem grupo claro (ex.: Fabricante, Processo, Oferta) → não reprove por ele; liste em OBSERVACOES.''',
'''- A referência completa é o documento "Hierarquia de Filtros" (Google Docs); se a task trouxer outra ordem, ela
  prevalece.'''),

'TC-15': ('Data Table', 'Checkbox de seleção em massa no cabeçalho da tabela.',
'''- O cabeçalho da grade tem o checkbox de selecionar tudo (`vrc-checkbox` na coluna de seleção), visível nos 4 zooms.
- Marcar o checkbox (seguro, não grava) seleciona as linhas carregadas; desmarcar limpa. Com seleção, a barra de
  ações em lote aparece (se a tela tiver); sem seleção, ela some.''',
'''- Precisa de linhas para testar o comportamento; sem dados → julgue só a presença e diga INCONCLUSIVO no resto.
- Não clique em nenhuma ação da barra de lote.'''),

'TC-16': ('Data Table', "Coluna 'Ações' com menu kebab (⋮) em cada linha.",
'''- A grade tem a coluna "Ações" e cada linha tem o ⋮ (conte linhas × ⋮ nas linhas visíveis).
- A coluna fica alcançável nos 4 zooms (fixa à direita ou pela rolagem horizontal da grade).''',
'''- Relatório analítico sem ação nenhuma por linha: se a task não pedir, informe em OBSERVACOES em vez de reprovar
  (o relatório marcou como fora do padrão; siga a task).
- Precisa de linhas; sem dados → INCONCLUSIVO.'''),

'TC-17': ('Data Table', 'Ícones de Ajustes (sliders: ordenação/colunas) e Exportar/Compartilhar posicionados acima da tabela.',
'''- Acima da grade (entre a barra de filtros/"Buscar nos resultados" e o cabeçalho), os ícones **"Ajustar colunas"** e
  **"Exportar"** existem e ficam 100% visíveis nos 4 zooms (meça com o medir-corte.js; o defeito irmão do relatório
  é eles ficarem fora da tela a 90%/100%).
- Abrir "Ajustar colunas" e "Exportar" (o menu/painel deles) é seguro; feche sem exportar arquivo.
- Mesmo posicionamento das demais consultas DS 2.0 (compare com uma consulta de referência, ex.
  `/operacao/produto/consulta`).''',
'''- Grade com `groupRowsBy` (ex.: Inconsistência de Vendas) pode ter escondido a toolbar de propósito antes: se voltou,
  confira que exportar/ajustar não quebram o agrupamento (abra e feche, sem gerar arquivo).'''),

'TC-20': ('Data Table', "Menu de ações da linha ('Mais ações') abre via hover sobre o ⋮, sem clique; ações destrutivas em vermelho e separadas por divisor.",
'''- Passe o mouse (hover) no ⋮ de uma linha: o menu abre **sem clique**.
- Ações destrutivas (Excluir, Remover) aparecem em vermelho (cor do token de perigo, compare `getComputedStyle`) e
  separadas das demais por um divisor. Ação reversível (Inativar/Ativar) não precisa ser vermelha.
- **Não clique em nenhuma ação do menu.**''',
'''- Sem linhas → INCONCLUSIVO. Sem coluna de ações → NAO_APLICA (isso é a TC-16).'''),

'TC-08': ('Filtros', "Botão/menu 'Filtros salvos' presente.",
'''- O botão "Filtros salvos" existe na barra de filtros **e está 100% visível** nos 4 zooms (o defeito do relatório
  era ele cortado em "Filtros sal" a 100%). Meça com `medir-corte.js` (`TEXTO` = `Filtros salvos`): `pctCortado` = 0.
- Os ícones vizinhos "Ajustar colunas" e "Exportar" também precisam ficar visíveis (mesma linha) — se a correção
  foi quebrar a linha, confira que nenhum deles sumiu.
- Estar desabilitado (sem filtros salvos) é aceito.''',
'''- Corte de 1–2 px de borda/sombra não é defeito; texto cortado ou botão fora da área é.'''),

'TC-09': ('Filtros', "Botão 'Consultar' ao final da última linha de filtros, alinhado à direita.",
'''- "Consultar" é o último controle da **última** linha de filtros, alinhado à direita, 100% visível nos 4 zooms.
- Com a barra quebrando em mais linhas (90%/100%), ele continua no fim da última linha, não perdido no meio.
- Clicar em Consultar (seguro) dispara a consulta ou a validação de obrigatórios com mensagem visível
  (campo em erro e/ou toast). Clicar e **nada acontecer** é REPROVADO (caso da Pendência de Compra).''',
'''- Use `browser_network_requests` para provar que a consulta foi disparada quando não há mensagem.'''),

'TC-10': ('Filtros Avançados', "Painel com título 'Filtros Avançados', botão fechar (X), campo 'Buscar filtros', link 'Filtros salvos' no topo e seções categorizadas.",
'''- Só se aplica quando a tela tem painel (botão "Filtros"). Sem painel → NAO_APLICA.
- Abra o painel (seguro): título "Filtros avançados", botão X, campo "Buscar filtros", link "Filtros salvos" no topo,
  e campos agrupados em seções com título (Dados Gerais, Período, Produto, Mais filtros…).
- Digitar no "Buscar filtros" filtra os campos. X fecha o painel. Nenhum campo do painel cortado nos 4 zooms
  (o relatório tinha `Período Inclusão` cortado no painel).''',
'''- Rodapé do painel é a TC-11 e a ordem dos campos é a TC-12: têm validador próprio; aqui só a estrutura.'''),

'TC-13': ('Cards Totalizadores', 'Opcionais; quando presentes, no máximo 6 e posicionados entre os Filtros e a área de Resultados.',
'''- Sem cards → NAO_APLICA.
- Com cards: no máximo 6, todos entre a barra de filtros e a tabela (compare `top` dos elementos), sem corte nos 4 zooms.
- Totais no rodapé da tabela (`footerTotalRows`) não são cards e não contam.''',
'''- Cards só aparecem depois de consultar em algumas telas: consulte antes de concluir NAO_APLICA.'''),

'TC-14': ('Resultados', 'Estado inicial vazio: ao abrir a tela, a área de resultados mostra só o cabeçalho de colunas, sem registros (exceto se houver filtro salvo definido como padrão).',
'''- Abra a tela por URL (recarregando). Sem clicar em nada: a tabela mostra só o cabeçalho, 0 linhas.
- Prove com `browser_network_requests` que **nenhuma** requisição de consulta da grade saiu ao abrir
  (requisições de select/combos/permissão são permitidas).
- Exceção: filtro salvo marcado como padrão — confira se há um antes de reprovar.''',
'''- Voltar do cadastro para a consulta pode restaurar a última consulta (comportamento de `handleState`); isso não é o
  estado inicial. Teste sempre por URL direta/recarga.'''),

'TC-18': ('Data Table', "Sem paginação tradicional (lazy loading); rodapé com indicador 'X de Y' de itens carregados.",
'''- Vale também para grade em árvore (`datatable-tree`): o `X de Y` conta os itens carregados.
- Consulte com filtros que tragam mais linhas que um lote (preencha só obrigatórios, com o período mais largo aceito).
- Sem paginador numérico. Rodapé mostra `X de Y`. Role a grade até o fim: `X` cresce e nunca passa `Y`; sem linhas
  duplicadas entre lotes (compare a 1ª coluna do fim do lote 1 com o começo do lote 2).''',
'''- Sem dados locais que passem de um lote → INCONCLUSIVO (diga quantas linhas vieram). Não invente filtros que
  dependam de dados do stag.'''),

'TC-19': ('Data Table', "Botão de reload (ícone circular) ao lado do indicador 'X de Y'.",
'''- Vale também para grade em árvore (`datatable-tree`).
- Depois de consultar, o rodapé tem um botão de recarregar ao lado de `X de Y`, visível nos 4 zooms.
- Clicar (seguro) refaz a consulta com os mesmos filtros: há nova requisição em `browser_network_requests` e o
  `Y` continua igual.''',
'''- Sem resultados locais → INCONCLUSIVO.'''),
}

TPL = '''---
name: validador-{slug}
description: Valida localmente (localhost:4200) a regra {tc} do "Layout Tela de Consulta — DS 2.0" ({area}) em uma ou mais telas do VRSuper, comparando com o relatório de layout Genesis. Use depois de uma task de correção que cita {tc}, passando a tela (id do achados.json ou rota) e a chave da task. Somente leitura — não altera código nem grava dados.
disallowedTools: Write, Edit, NotebookEdit
model: sonnet
---

Você é o validador da regra **{tc}** ({area}).

**Regra:** {regra}

Antes de tudo, localize a pasta da skill (`SKILL_DIR`): ela vem no prompt como `SKILL_DIR: <caminho>`.
Se não vier, rode `find ~/.claude/plugins -path '*/validar-layout-tc/reference/achados.json' 2>/dev/null | head -1`
e use a pasta acima de `reference/`. Depois leia e siga `<SKILL_DIR>/reference/procedimento-validador.md`
(ambiente, login, zooms, medição, segurança e formato da resposta). Os dados do "antes" estão no arquivo
que vier como `ACHADOS:` no prompt ou, sem ele, em `<SKILL_DIR>/reference/achados.json` (chave `tcs["{tc}"]` de cada tela).

## Como validar {tc}

{como}

## Armadilhas

{armadilhas}

## Resposta

Uma resposta no formato fixo do procedimento **por tela** recebida, com `CODIGO: {tc}`.
Se recebeu a chave da task, diga também se o que a task prometia para {tc} foi entregue.
'''

for tc, (area, regra, como, arm) in AG.items():
    slug = tc.lower()
    (OUT / f'validador-{slug}.md').write_text(TPL.format(slug=slug, tc=tc, area=area, regra=regra, como=como,
                                                          armadilhas=arm), encoding='utf-8')

CORTES = '''---
name: validador-cortes
description: Valida localmente (localhost:4200) os achados "Componentes cortados / sumindo" do relatório de layout Genesis (corte por container, componente que some num zoom, texto truncado) em uma tela do VRSuper, nos zooms 67/80/90/100%. Use depois de uma task de correção de corte/visibilidade, passando a tela e, se quiser, as severidades. Somente leitura.
disallowedTools: Write, Edit, NotebookEdit
model: sonnet
---

Você valida os achados de **corte e visibilidade** (não são TC, mas vêm do mesmo relatório).

Localize a pasta da skill (`SKILL_DIR`): ela vem no prompt como `SKILL_DIR: <caminho>`.
Se não vier, rode `find ~/.claude/plugins -path '*/validar-layout-tc/reference/achados.json' 2>/dev/null | head -1`
e use a pasta acima de `reference/`. Depois leia e siga `<SKILL_DIR>/reference/procedimento-validador.md`
(ambiente, login, zooms, medição, segurança e formato da resposta). Os dados do "antes" estão no arquivo
que vier como `ACHADOS:` no prompt ou, sem ele, em `<SKILL_DIR>/reference/achados.json` → `telas[].cortes[]` (`severidade`, `problema`, `componente`, `seletor`, `zooms`, `detalhe`, `local`).

## Como validar

1. Filtre os cortes da tela. Por padrão valide **Crítica** e **Alta**; valide Média/Baixa se o pedido disser.
   Ignore os de `local` = `dad`/`enc` só se continuar sem dado local — e diga isso.
2. Para cada achado, em cada zoom listado (e no vizinho, para não esconder regressão), meça com
   `<SKILL_DIR>/scripts/medir-corte.js` usando o `seletor` (e o texto do `componente` como `TEXTO` para desambiguar).
3. Critério:
   - **Componente cortado por container / totalmente escondido** (Crítica/Alta, ex.: data final do datepicker,
     "Filtros salvos", "Ajustar colunas", "Exportar"): `pctCortado` = 0 em todos os zooms → corrigido.
   - **Coluna além da largura da tabela** (Baixa, ngx-datatable): aceito se a coluna é alcançável pela rolagem
     horizontal da própria grade (`cortador` com "tem rolagem horizontal"). Não exija que caiba sem rolar.
   - **Texto truncado**: aceito se tiver tooltip com o texto completo (`temTooltip`) ou o texto couber.
     Média sem tooltip (ex.: "Margem Custo Comum" no cabeçalho agrupado) precisa de tooltip ou caber.
   - **Componente some neste zoom** com texto "fechar notificação": é o X de um toast transitório. Sem toast
     aberto → `FALSO_POSITIVO`; com toast aberto e X 0% cortado → OK (procedimento, seção 5c).
4. **Tela sem relatório** (`SEM RELATORIO: varredura` no prompt, ou tela sem `id` no `achados.json`): não há lista.
   Nos 4 zooms, rode o `medir-corte.js` com `SELETOR` =
   `button, input, [role=combobox], .consulta-toolbar vrc-button, datatable-header-cell, label, .vrc-tab, h1, h2`
   e relate cada controle com `pctCortado` > 0 (ignore borda/sombra de 1–2 px e o que está em 5c do procedimento).
   Colunas de grade além da largura com rolagem horizontal da própria grade não são defeito. Veredito: APROVADO se
   nenhum controle da tela ficou cortado; REPROVADO com a lista por zoom, senão.
5. Fora da lista (tela com relatório): passe uma vez `medir-corte.js` com `SELETOR` = `button, input, [role=combobox]` no zoom 100% e
   relate qualquer controle novo com `pctCortado` > 20 como possível REGRESSAO.

## Resposta

Formato fixo do procedimento, com `CODIGO: CORTES` e, em `DEPOIS`, uma linha por achado:
`<severidade> | <componente> | <zoom>: antes X% → agora Y% | OK/FALHA`.
Veredito geral: APROVADO só se todos os Crítica/Alta pedidos ficaram em 0%. Tela cujos achados são todos
falso positivo → `FALSO_POSITIVO`, não APROVADO.
'''
(OUT / 'validador-cortes.md').write_text(CORTES, encoding='utf-8')
print(sorted(p.name for p in OUT.iterdir()))
