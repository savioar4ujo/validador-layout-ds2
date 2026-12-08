"""Identifica as telas que precisam ser validadas a partir dos arquivos alterados no clone do VRSuper.

Uso:
  python3 -I identificar-telas.py --repo <clone> [--base <ref>] [--saida <arquivo.json>] [--amplo 25]

- base padrão: merge-base de HEAD com origin/main (ou main). Entram commits da branch, alterações não commitadas
  e arquivos novos não rastreados.
- Roda o scripts/mapear-diff.js no container do front que monta o clone (docker) ou, sem ele, no node do host.
- Cruza as rotas com reference/menu.json (telas do menu) e reference/achados.json (relatório de layout).
Imprime um resumo legível e grava o JSON completo em --saida.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile

AQUI = os.path.dirname(os.path.abspath(__file__))
REF = os.path.join(AQUI, '..', 'reference')
LOCALES = 'src/assets/translations-i18n/frontend'


def git(repo, *a, check=True):
    r = subprocess.run(['git', '-C', repo, *a], capture_output=True, text=True)
    if check and r.returncode:
        raise SystemExit(f'git {" ".join(a)}: {r.stderr.strip()}')
    return r.stdout


def base_padrao(repo):
    for ref in ('origin/main', 'main'):
        r = subprocess.run(['git', '-C', repo, 'merge-base', 'HEAD', ref], capture_output=True, text=True)
        if r.returncode == 0:
            return r.stdout.strip(), ref
    raise SystemExit('não achei origin/main nem main para calcular a base; passe --base')


def flat(d, p=''):
    out = {}
    for k, v in d.items():
        kk = f'{p}.{k}' if p else k
        out.update(flat(v, kk) if isinstance(v, dict) else {kk: v})
    return out


def chaves_alteradas(repo, base, arquivos):
    chaves = set()
    for f in arquivos:
        if not (f.startswith(LOCALES) and f.endswith('.json')):
            continue
        try:
            antes = flat(json.loads(git(repo, 'show', f'{base}:{f}', check=False) or '{}'))
        except json.JSONDecodeError:
            antes = {}
        caminho = os.path.join(repo, f)
        depois = flat(json.load(open(caminho, encoding='utf-8'))) if os.path.exists(caminho) else {}
        for k in set(antes) | set(depois):
            if antes.get(k) != depois.get(k):
                chaves.add(k)
    return sorted(chaves)


def container_do_clone(repo):
    if not shutil.which('docker'):
        return None, None
    r = subprocess.run(['docker', 'ps', '--format', '{{.Names}}'], capture_output=True, text=True)
    for nome in r.stdout.split():
        m = subprocess.run(['docker', 'inspect', nome, '--format',
                            '{{range .Mounts}}{{.Source}}|{{.Destination}}\n{{end}}'], capture_output=True, text=True)
        for linha in m.stdout.splitlines():
            src, _, dst = linha.partition('|')
            if src and os.path.realpath(src) == os.path.realpath(repo):
                ok = subprocess.run(['docker', 'exec', nome, 'test', '-d', f'{dst}/node_modules/typescript'])
                if ok.returncode == 0:
                    return nome, dst
    return None, None


def rodar_mapeador(repo, changed, keys, amplo):
    script = os.path.join(AQUI, 'mapear-diff.js')
    with tempfile.TemporaryDirectory() as t:
        open(f'{t}/changed.txt', 'w').write('\n'.join(changed))
        open(f'{t}/keys.txt', 'w').write('\n'.join(keys))
        nome, dst = container_do_clone(repo)
        if nome:
            tmp = '/tmp/validador-layout-mapear'
            subprocess.run(['docker', 'exec', nome, 'mkdir', '-p', tmp], check=True)
            for f in ('changed.txt', 'keys.txt'):
                subprocess.run(['docker', 'cp', f'{t}/{f}', f'{nome}:{tmp}/{f}'], check=True)
            subprocess.run(['docker', 'cp', script, f'{nome}:{tmp}/mapear-diff.js'], check=True)
            r = subprocess.run(['docker', 'exec', nome, 'node', f'{tmp}/mapear-diff.js', '--root', dst,
                                '--changed', f'{tmp}/changed.txt', '--keys', f'{tmp}/keys.txt', '--amplo', str(amplo)],
                               capture_output=True, text=True)
            onde = f'container {nome}'
        elif shutil.which('node') and os.path.isdir(os.path.join(repo, 'node_modules', 'typescript')):
            r = subprocess.run(['node', script, '--root', repo, '--changed', f'{t}/changed.txt',
                                '--keys', f'{t}/keys.txt', '--amplo', str(amplo)], capture_output=True, text=True)
            onde = 'node do host'
        else:
            raise SystemExit('Sem onde rodar o mapeador: suba o front (docker compose up -d) ou tenha node + node_modules '
                             'no clone.')
        if r.returncode:
            raise SystemExit(f'mapear-diff.js falhou ({onde}): {r.stderr.strip()[:2000]}')
        return json.loads(r.stdout), onde


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo', default=os.getcwd())
    ap.add_argument('--base')
    ap.add_argument('--saida')
    ap.add_argument('--amplo', type=int, default=25)
    a = ap.parse_args()
    repo = git(a.repo, 'rev-parse', '--show-toplevel').strip()
    if not os.path.exists(os.path.join(repo, 'angular.json')):
        raise SystemExit(f'{repo} não parece o clone do VRSuper (sem angular.json)')
    if a.base:
        base, ref = git(repo, 'rev-parse', a.base).strip(), a.base
    else:
        base, ref = base_padrao(repo)
    changed = sorted(set(git(repo, 'diff', '--name-only', base).split())
                     | set(git(repo, 'ls-files', '--others', '--exclude-standard').split()))
    keys = chaves_alteradas(repo, base, changed)
    mapa, onde = rodar_mapeador(repo, changed, keys, a.amplo)

    menu = json.load(open(os.path.join(REF, 'menu.json'), encoding='utf-8'))['telas']
    achados = {t['id']: t for t in json.load(open(os.path.join(REF, 'achados.json'), encoding='utf-8'))['telas']}

    def tela_do_menu(rota):
        cands = [m for m in menu if rota == m['rota'] or rota.startswith(m['rota'] + '/')]
        return max(cands, key=lambda m: len(m['rota'])) if cands else None

    telas = {}
    amplos, globais = [], []

    def natureza(origem):
        if origem.startswith('chave ') or origem.endswith(('.html', '.scss', '.css', '.component.ts', '.directive.ts',
                                                           '.pipe.ts')):
            return 'visual'
        return 'logica'

    def registrar(rota, motivo, cadeia):
        m = tela_do_menu(rota)
        chave = m['rota'] if m else rota
        t = telas.setdefault(chave, {'rota': chave, 'menu': m['menu'] if m else None, 'formulario': m and m['formulario'],
                                     'achados': m['achados'] if m else [], 'rotasTocadas': set(), 'motivos': [],
                                     'natureza': 'logica'})
        if natureza(motivo) == 'visual':
            t['natureza'] = 'visual'
        t['rotasTocadas'].add(rota)
        if len(t['motivos']) < 6:
            t['motivos'].append({'por': motivo, 'cadeia': cadeia})

    for item in mapa['arquivos']:
        if item['tipo'] == 'global':
            globais.append(item['arquivo'])
        elif item['amplo']:
            amplos.append({'origem': item['arquivo'], 'telas': len(item['rotas'])})
        else:
            for r, cad in item['rotas'].items():
                registrar(r, item['arquivo'], cad)
    for k in mapa['chaves']:
        if k['amplo']:
            amplos.append({'origem': f'chave {k["chave"]}', 'telas': len(k['rotas'])})
        else:
            for r, cad in k['rotas'].items():
                registrar(r, f'chave {k["chave"]}', cad)

    for t in telas.values():
        t['rotasTocadas'] = sorted(t['rotasTocadas'])
        pend = []
        for aid in t['achados']:
            at = achados[aid]
            pend += [c for c, v in at['tcs'].items() if v['status'].startswith('❌') and not v['desconsiderada']]
            if any(c['severidade'] in ('Crítica', 'Alta') and c['local'] in ('ok', 'par') for c in at['cortes']):
                pend.append('cortes')
        t['pendenciasRelatorio'] = sorted(set(pend))

    sem_tela = [i['arquivo'] for i in mapa['arquivos'] if i['tipo'] in ('codigo',) and not i['rotas']]
    out = {
        'repo': repo, 'base': f'{ref} ({base[:10]})', 'head': git(repo, 'rev-parse', '--short', 'HEAD').strip(),
        'branch': git(repo, 'branch', '--show-current').strip(), 'mapeadoEm': onde,
        'arquivosAlterados': len(changed), 'chavesI18nAlteradas': keys,
        'telas': sorted(telas.values(), key=lambda t: (t['natureza'] != 'visual', t['menu'] is None, t['menu'] or t['rota'])),
        'impactoAmplo': amplos, 'globais': globais, 'semTela': sem_tela,
        'ignorados': [i['arquivo'] for i in mapa['arquivos'] if i['tipo'] in ('ignorado', 'removido', 'sem-dono')],
    }
    if a.saida:
        json.dump(out, open(a.saida, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

    print(f'Branch {out["branch"]} @ {out["head"]} contra {out["base"]}: {len(changed)} arquivo(s) alterado(s), '
          f'{len(keys)} chave(s) de tradução. Mapeado no {onde}.')
    vis = sum(1 for t in telas.values() if t['natureza'] == 'visual')
    print(f'\nTelas afetadas ({len(telas)}: {vis} por mudança visual, {len(telas) - vis} só por lógica):')
    for t in out['telas']:
        nome = t['menu'] or f'{t["rota"]} (fora do menu)'
        pend = f' — pendências do relatório: {", ".join(t["pendenciasRelatorio"])}' if t['pendenciasRelatorio'] else ''
        tag = 'VISUAL' if t['natureza'] == 'visual' else 'só lógica'
        print(f'  - [{tag}] {nome} [{t["rota"]}]{pend}')
        print(f'      por: {", ".join(sorted({m["por"] for m in t["motivos"]}))}')
    if amplos:
        print('\nImpacto amplo (componente/chave compartilhada; validar por escopo ou --tudo):')
        for x in amplos:
            print(f'  - {x["origem"]}: {x["telas"]} telas')
    if globais:
        print(f'\nArquivos globais (afetam todas as telas): {", ".join(globais)}')
    if sem_tela:
        print(f'\nCódigo sem tela alcançável (serviço/teste/código morto?): {", ".join(sem_tela)}')
    if a.saida:
        print(f'\nDetalhe (cadeia arquivo → tela): {a.saida}')


if __name__ == '__main__':
    sys.exit(main())
