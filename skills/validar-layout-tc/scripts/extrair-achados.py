"""Gera reference/achados.json a partir do relatório HTML de validação de layout.

Uso: python3 -I extrair-achados.py <relatorio.html> <saida.json>
"""
import json
import re
import sys
from html.parser import HTMLParser
from urllib.parse import urlparse


class Parser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.telas = []
        self.tela = None
        self.stack = []
        self.text = []
        self.row = None
        self.cell = None
        self.table_kind = None
        self.capture_p = False
        self.p_class = ''

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if tag == 'details' and a.get('id'):
            self.tela = {'id': a['id'], 'titulo': '', 'menu': '', 'url': '', 'notas': [],
                         'erro': None, 'tcs': {}, 'cortes': []}
            self.telas.append(self.tela)
        if self.tela is None:
            return
        if tag == 'h4':
            self.text = []
            self.stack.append('h4')
        elif tag == 'h3':
            self.text = []
            self.stack.append('h3')
        elif tag == 'p':
            self.capture_p = True
            self.p_class = a.get('class', '')
            self.text = []
        elif tag == 'span' and a.get('class') == 'muted' and not self.tela['menu'] and self.stack == []:
            self.stack.append('menu')
            self.text = []
        elif tag == 'tr' and 'achado' in a.get('class', ''):
            self.row = {'local': a.get('data-local'), 'cells': []}
        elif tag == 'tr' and 'tc-row' in a.get('class', ''):
            self.row = {'tc': True, 'desc': 'tc-desc' in a.get('class', ''), 'cells': []}
        elif tag == 'td' and self.row is not None:
            self.cell = []
        elif tag == 'br' and self.cell is not None:
            self.cell.append('\n')

    def handle_endtag(self, tag):
        if self.tela is None:
            return
        if tag in ('h3', 'h4') and self.stack and self.stack[-1] == tag:
            self.stack.pop()
            if tag == 'h3':
                self.tela['titulo'] = ''.join(self.text).strip()
        elif tag == 'span' and self.stack and self.stack[-1] == 'menu':
            self.stack.pop()
            self.tela['menu'] = ''.join(self.text).strip()
        elif tag == 'p' and self.capture_p:
            self.capture_p = False
            t = ''.join(self.text).strip()
            if t.startswith('https://'):
                self.tela['url'] = urlparse(t.split(' ')[0]).path
            elif 'st-falha' in self.p_class:
                self.tela['erro'] = t
            elif t and 'st-ok' not in self.p_class and not t.startswith('Fonte do padrão'):
                self.tela['notas'].append(t)
        elif tag == 'td' and self.cell is not None:
            self.row['cells'].append(re.sub(r'[ \t]+', ' ', ''.join(self.cell)).strip())
            self.cell = None
        elif tag == 'tr' and self.row is not None:
            c = self.row['cells']
            if self.row.get('tc'):
                regra, _, evid = c[3].partition('\n')
                status = c[2].split('\n')[0]
                # O relatório marcou algumas regras como "Desconsiderada" por engano: vale o status original
                # ("era: ❌ Fora do padrão · ...").
                m = re.search(r'era:\s*([^·\n]+)', c[2])
                if self.row['desc'] and m:
                    status = m.group(1).strip()
                self.tela['tcs'][c[0]] = {'area': c[1], 'status': status,
                                          'regra': regra.strip(), 'evidencia': evid.strip()}
            elif len(c) >= 5:
                comp, _, sel = c[2].partition('\n')
                self.tela['cortes'].append({'severidade': c[0], 'problema': c[1],
                                            'componente': comp.strip(), 'seletor': sel.strip(),
                                            'zooms': c[3], 'detalhe': c[4], 'local': self.row['local']})
            self.row = None
        elif tag == 'details':
            self.tela = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)
        else:
            self.text.append(data)


p = Parser()
p.feed(open(sys.argv[1], encoding='utf-8').read())
json.dump({'fonte': sys.argv[1].split('/')[-1], 'telas': p.telas}, open(sys.argv[2], 'w', encoding='utf-8'),
          ensure_ascii=False, indent=1)
print(len(p.telas), 'telas;', sum(len(t['cortes']) for t in p.telas), 'cortes;',
      sum(1 for t in p.telas for k, v in t['tcs'].items() if v['status'].startswith('❌')), 'TCs fora do padrão,',
      sum(1 for t in p.telas for k, v in t['tcs'].items() if v['status'].startswith('⚠')), 'não verificados')
