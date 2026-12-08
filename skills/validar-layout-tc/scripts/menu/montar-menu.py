"""Monta reference/menu.json a partir do menu-raw.json (dump-menu.ts) e das traduções. Chamado por gerar-menu.sh."""
import datetime
import json
import sys

T, REF, ENUM, UH, SH = sys.argv[1:6]


def loader(p):
    d = json.load(open(p, encoding='utf-8'))

    def tr(k):
        cur = d
        for part in k.split('.'):
            if not isinstance(cur, dict) or part not in cur:
                return None
            cur = cur[part]
        return cur if isinstance(cur, str) else None
    return tr


pt, en = loader(f'{T}/pt-BR.json'), loader(f'{T}/en-US.json')
PAIS = {1058: 'BR', 5860: 'PY', 2496: 'US'}
raw = json.load(open(f'{T}/menu-raw.json', encoding='utf-8'))
ach = json.load(open(f'{REF}/achados.json', encoding='utf-8'))
telas = []
for m in raw:
    rota = m['rota']
    telas.append({
        'formulario': m['formulario'],
        'modulo': pt(m['labels'][0]) or m['labels'][0],
        'menu': ' > '.join(pt(k) or k for k in m['labels']),
        'menuEn': ' > '.join(en(k) or k for k in m['labels']),
        'rota': rota,
        'paises': [PAIS.get(p, str(p)) for p in (m['paises'] or [])],
        'achados': [t['id'] for t in ach['telas'] if t['url'] == rota or t['url'].startswith(rota + '/')],
        'chaves': m['labels'],
    })
out = {'fonte': {'VRMasterAPIUsuario': f'origin/main {UH} (src/models/data-permissions.ts)', 'vrl-enum': ENUM,
                 'VRSuper': f'origin/main {SH} (traduções)', 'gerado': datetime.date.today().isoformat()},
       'telas': telas}
json.dump(out, open(f'{REF}/menu.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
print(len(telas), 'telas no menu;', sum(1 for t in telas if t['achados']), 'com achados do relatório')
