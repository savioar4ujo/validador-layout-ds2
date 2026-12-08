// Mapeia arquivos alterados do VRSuper para as rotas (telas) que eles afetam.
//
// Uso (na raiz do clone, ou dentro do container do front):
//   node mapear-diff.js --root <raiz do clone> --changed <arquivo com 1 caminho por linha>
//                       [--keys <arquivo com chaves i18n alteradas>] [--out <saida.json>]
//
// Como funciona:
//  1. Lê a árvore de rotas do Angular a partir de src/app/app.routes.ts com o parser do TypeScript
//     (path, loadChildren, loadComponent, component, children, redirectTo e getPageRoutes()).
//  2. Monta o grafo reverso de dependências: quem importa cada arquivo (import estático/dinâmico, export from),
//     de quem é cada template/estilo (templateUrl/styleUrl) e quem usa cada seletor de componente/diretiva/pipe
//     nos templates.
//  3. A partir de cada arquivo alterado, sobe pelo grafo até chegar em arquivos que são entrada de rota.
// Não precisa do Angular rodando; precisa só do pacote `typescript` do node_modules do clone.

const fs = require('fs');
const path = require('path');

const args = {};
for (let i = 2; i < process.argv.length; i += 2) args[process.argv[i].replace(/^--/, '')] = process.argv[i + 1];
const ROOT = path.resolve(args.root || process.cwd());
const ts = require(require.resolve('typescript', { paths: [ROOT] }));
const APP = path.join(ROOT, 'src/app');
const MAX_ROTAS_AMPLO = Number(args.amplo || 25);

const rel = (f) => path.relative(ROOT, f).split(path.sep).join('/');

// ---------- arquivos ----------
function walk(dir, out = []) {
  for (const e of fs.readdirSync(dir, { withFileTypes: true })) {
    const p = path.join(dir, e.name);
    if (e.isDirectory()) { if (e.name !== 'node_modules') walk(p, out); }
    else out.push(p);
  }
  return out;
}
const all = walk(path.join(ROOT, 'src'));
const tsFiles = all.filter((f) => f.endsWith('.ts') && !f.endsWith('.spec.ts') && !f.endsWith('.d.ts'));
const htmlFiles = all.filter((f) => f.endsWith('.html'));
const tsSet = new Set(tsFiles);

const ALIASES = [
  ['@vrsuper/shared/', 'src/app/shared/'], ['@vrsuper/pages/', 'src/app/pages/'],
  ['@vrsuper/guards/', 'src/app/guards/'], ['@vrsuper/interceptors/', 'src/app/interceptors/'],
  ['@vrsuper/env/', 'src/environments/'], ['@vrsuper/assets/', 'src/assets/'], ['src/', 'src/'],
];
function resolveSpec(from, spec) {
  let base = null;
  if (spec.startsWith('.')) base = path.resolve(path.dirname(from), spec);
  else for (const [a, t] of ALIASES) if (spec.startsWith(a)) { base = path.join(ROOT, t, spec.slice(a.length)); break; }
  if (!base) return null;
  for (const c of [base, base + '.ts', path.join(base, 'index.ts')]) if (tsSet.has(c)) return c;
  return null;
}

// ---------- parse ----------
const info = new Map(); // file -> {imports:Map(local->file), deps:Set(file), kind, selector, pipe, template, owns:[], sf}
function strOf(n) { return n && (ts.isStringLiteral(n) || ts.isNoSubstitutionTemplateLiteral(n)) ? n.text : null; }
function prop(obj, name) {
  if (!obj || !ts.isObjectLiteralExpression(obj)) return null;
  for (const p of obj.properties) if (p.name && (p.name.text === name || p.name.escapedText === name)) return p.initializer || p;
  return null;
}
for (const f of tsFiles) {
  const src = fs.readFileSync(f, 'utf8');
  const sf = ts.createSourceFile(f, src, ts.ScriptTarget.Latest, true);
  const i = { imports: new Map(), deps: new Set(), kind: null, selectors: [], pipe: null, template: '', owns: [], sf, consts: new Map() };
  const visit = (n) => {
    if ((ts.isImportDeclaration(n) || ts.isExportDeclaration(n)) && n.moduleSpecifier) {
      const t = resolveSpec(f, n.moduleSpecifier.text);
      if (t) {
        i.deps.add(t);
        const ic = n.importClause;
        if (ic) {
          if (ic.name) i.imports.set(ic.name.text, t);
          const nb = ic.namedBindings;
          if (nb && ts.isNamedImports(nb)) for (const el of nb.elements) i.imports.set(el.name.text, t);
        }
      }
    }
    if (ts.isCallExpression(n) && n.expression.kind === ts.SyntaxKind.ImportKeyword && n.arguments[0]) {
      const t = resolveSpec(f, n.arguments[0].text || '');
      if (t) i.deps.add(t);
    }
    if (ts.isVariableDeclaration(n) && ts.isIdentifier(n.name) && n.initializer) i.consts.set(n.name.text, n.initializer);
    if (ts.isDecorator(n) && ts.isCallExpression(n.expression)) {
      const name = n.expression.expression.getText(sf);
      const meta = n.expression.arguments[0];
      if (['Component', 'Directive', 'Pipe', 'NgModule'].includes(name)) {
        i.kind = name;
        const sel = strOf(prop(meta, 'selector'));
        if (sel) i.selectors = sel.split(',').map((s) => s.trim()).filter(Boolean);
        if (name === 'Pipe') i.pipe = strOf(prop(meta, 'name'));
        const tu = strOf(prop(meta, 'templateUrl'));
        if (tu) i.owns.push(path.resolve(path.dirname(f), tu));
        const tpl = prop(meta, 'template');
        if (tpl) i.template = tpl.getText(sf);
        for (const k of ['styleUrl', 'styleUrls']) {
          const s = prop(meta, k);
          if (!s) continue;
          const arr = ts.isArrayLiteralExpression(s) ? s.elements : [s];
          for (const e of arr) { const v = strOf(e); if (v) i.owns.push(path.resolve(path.dirname(f), v)); }
        }
      }
    }
    ts.forEachChild(n, visit);
  };
  visit(sf);
  info.set(f, i);
}

// ---------- rotas ----------
const routeEntries = new Map(); // file -> Set(rota)
const rotas = new Set();
const join = (a, b) => '/' + [a, b].join('/').split('/').filter(Boolean).join('/');
function addEntry(file, rota) {
  if (!file) return;
  if (!routeEntries.has(file)) routeEntries.set(file, new Set());
  routeEntries.get(file).add(rota);
}
function identFile(file, id) {
  const i = info.get(file);
  if (!i) return null;
  if (i.imports.has(id)) return i.imports.get(id);
  if (i.consts.has(id) || new RegExp(`class\\s+${id}\\b`).test(i.sf.text)) return file;
  return null;
}
function identConst(file, id, depth = 0) {
  const i = info.get(file);
  if (!i || depth > 3) return null;
  if (i.consts.has(id)) return { file, node: i.consts.get(id) };
  const t = i.imports.get(id);
  return t ? identConst(t, id, depth + 1) : null;
}
function pathText(file, n) {
  const s = strOf(n);
  if (s !== null) return s;
  if (n && ts.isIdentifier(n)) { const c = identConst(file, n.text); if (c) return pathText(c.file, c.node); }
  return '';
}
function importTarget(file, fn) {
  let t = null;
  const v = (n) => {
    if (ts.isCallExpression(n) && n.expression.kind === ts.SyntaxKind.ImportKeyword) t = resolveSpec(file, n.arguments[0].text || '');
    if (!t) ts.forEachChild(n, v);
  };
  if (fn) v(fn);
  return t;
}
const isRouteArray = (n) => ts.isArrayLiteralExpression(n) && n.elements.some((e) => ts.isObjectLiteralExpression(e) && prop(e, 'path'));
function rootRouteArrays(file) {
  const out = [];
  const v = (n) => {
    if (isRouteArray(n)) {
      let p = n.parent, nested = false;
      while (p) { if (ts.isPropertyAssignment(p) && p.name.getText() === 'children') { nested = true; break; } p = p.parent; }
      if (!nested) { out.push(n); return; }
    }
    ts.forEachChild(n, v);
  };
  v(info.get(file).sf);
  return out;
}
const seen = new Set();
function resolveFile(file, prefix, depth = 0) {
  if (!file || depth > 15) return;
  const key = file + '|' + prefix;
  if (seen.has(key)) return;
  seen.add(key);
  addEntry(file, prefix);
  const arrays = rootRouteArrays(file);
  if (arrays.length) { for (const a of arrays) processArray(a, file, prefix, depth); return; }
  for (const d of info.get(file).deps) if (/routing|routes/i.test(path.basename(d))) resolveFile(d, prefix, depth + 1);
}
function processArray(arr, file, prefix, depth) {
  for (const e of arr.elements) {
    if (ts.isObjectLiteralExpression(e)) processRoute(e, file, prefix, depth);
    else if (ts.isSpreadElement(e)) {
      const x = e.expression;
      if (ts.isCallExpression(x) && x.expression.getText() === 'getPageRoutes') {
        const o = x.arguments[0];
        for (const [k, seg] of [['consultaComponent', 'consulta'], ['cadastroComponent', 'cadastro'], ['editarComponent', 'editar/:id']]) {
          const v = prop(o, k);
          if (v && ts.isIdentifier(v)) { const r = join(prefix, seg); rotas.add(r); addEntry(identFile(file, v.text), r); }
        }
      } else if (ts.isIdentifier(x)) {
        const c = identConst(file, x.text);
        if (c && ts.isArrayLiteralExpression(c.node)) processArray(c.node, c.file, prefix, depth);
      }
    }
  }
}
function processRoute(o, file, prefix, depth) {
  const full = join(prefix, pathText(file, prop(o, 'path')));
  if (prop(o, 'redirectTo')) return;
  rotas.add(full);
  const comp = prop(o, 'component');
  if (comp && ts.isIdentifier(comp)) addEntry(identFile(file, comp.text), full);
  const lc = prop(o, 'loadComponent');
  if (lc) addEntry(importTarget(file, lc), full);
  const lch = prop(o, 'loadChildren');
  if (lch) resolveFile(importTarget(file, lch), full, depth + 1);
  const ch = prop(o, 'children');
  if (ch && ts.isArrayLiteralExpression(ch)) processArray(ch, file, full, depth);
  else if (ch && ts.isIdentifier(ch)) { const c = identConst(file, ch.text); if (c) processArray(c.node, c.file, full, depth); }
}
const appRoutes = [path.join(APP, 'app.routes.ts'), path.join(APP, 'app-routing.module.ts')].find((f) => tsSet.has(f));
resolveFile(appRoutes, '');

// ---------- grafo reverso ----------
const rev = new Map();
const addRev = (dep, user, como) => {
  if (!rev.has(dep)) rev.set(dep, []);
  rev.get(dep).push([user, como]);
};
const owner = new Map(); // html/scss -> ts
for (const [f, i] of info) {
  for (const d of i.deps) addRev(d, f, 'import');
  for (const o of i.owns) owner.set(o, f);
}
const tplOf = new Map();
for (const [f, i] of info) {
  let t = i.template;
  for (const o of i.owns) if (o.endsWith('.html') && fs.existsSync(o)) t += fs.readFileSync(o, 'utf8');
  if (t) tplOf.set(f, t);
}
const esc = (s) => s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');
// domínio = pasta em src/app/pages/<domínio>; o resto é 'shared'. Dois componentes com o mesmo seletor em módulos
// diferentes (ex.: vr-pesquisa-cadastro em compra e em crm): o uso vale para o do mesmo domínio de quem usa.
const dominio = (f) => { const m = rel(f).match(/^src\/app\/pages\/([^/]+)\//); return m ? m[1] : 'shared'; };
const declarantes = new Map();
for (const [f, i] of info) for (const s of i.selectors) {
  if (!declarantes.has(s)) declarantes.set(s, []);
  declarantes.get(s).push(f);
}
const selUsers = new Map(); // declarable ts -> [user ts]
for (const [f, i] of info) {
  const res = [];
  for (const s of i.selectors) {
    const el = s.match(/^([a-z][\w-]*)/);
    const at = s.match(/\[([\w-]+)\]/);
    if (el && !s.startsWith('[')) res.push(new RegExp(`<${esc(el[1])}[\\s>/]`));
    if (at) res.push(new RegExp(`[\\s\\[(]${esc(at[1])}[\\s=\\]>)]`, 'i'));
  }
  if (i.pipe) res.push(new RegExp(`\\|\\s*${esc(i.pipe)}\\b`));
  if (!res.length) continue;
  const rivais = new Set(i.selectors.flatMap((x) => declarantes.get(x) || []).filter((g) => g !== f));
  const users = [];
  for (const [u, t] of tplOf) {
    if (u === f || !res.some((r) => r.test(t))) continue;
    if (rivais.size) {
      const du = dominio(u);
      const doMesmo = [...rivais].some((g) => dominio(g) === du);
      if (dominio(f) !== du && (doMesmo || dominio(f) !== 'shared')) continue;
    }
    users.push(u);
  }
  selUsers.set(f, users);
}
const declarable = (f) => ['Component', 'Directive', 'Pipe'].includes(info.get(f)?.kind);
const isModule = (f) => info.get(f)?.kind === 'NgModule';

function rotasDe(seed) {
  const found = new Map(); // rota -> cadeia
  const q = [[seed, [rel(seed)]]];
  const vis = new Set([seed]);
  while (q.length) {
    const [f, cadeia] = q.shift();
    if (routeEntries.has(f)) for (const r of routeEntries.get(f)) if (!found.has(r)) found.set(r, cadeia);
    if (cadeia.length > 14 || vis.size > 4000) continue;
    const nexts = [];
    for (const u of selUsers.get(f) || []) nexts.push([u, 'usa seletor']);
    // chegou numa entrada de rota: módulo/rota para aqui; componente só segue para quem o embute por seletor
    if (routeEntries.has(f) && f !== seed) { for (const [u] of nexts) if (!vis.has(u)) { vis.add(u); q.push([u, [...cadeia, rel(u)]]); } continue; }
    for (const [u, como] of rev.get(f) || []) {
      if (declarable(f) && isModule(u) && !routeEntries.has(u)) continue; // declarado em módulo: vale o uso do seletor
      nexts.push([u, como]);
    }
    for (const [u] of nexts) if (!vis.has(u)) { vis.add(u); q.push([u, [...cadeia, rel(u)]]); }
  }
  // fica só a rota mais específica de cada ramo (sem '/', '/compra' quando já há '/compra/pedido-compra/...')
  const ks = [...found.keys()].filter((r) => r && r !== '/');
  for (const r of [...found.keys()]) if (!ks.includes(r) || ks.some((o) => o !== r && o.startsWith(r + '/'))) found.delete(r);
  return found;
}

// ---------- entradas ----------
const changed = fs.existsSync(args.changed || '') ? fs.readFileSync(args.changed, 'utf8').split('\n').map((s) => s.trim()).filter(Boolean) : [];
const keys = fs.existsSync(args.keys || '') ? fs.readFileSync(args.keys, 'utf8').split('\n').map((s) => s.trim()).filter(Boolean) : [];
const GLOBAL = [/^src\/styles\.scss$/, /^src\/app\/app\.(config|component)\./, /^angular\.json$/, /^package\.json$/, /^src\/index\.html$/, /^src\/main\.ts$/, /^src\/app\/pages\/scss\//];

const saida = { rotasConhecidas: rotas.size, arquivos: [], chaves: [] };
for (const c of changed) {
  const abs = path.join(ROOT, c);
  const item = { arquivo: c, tipo: null, rotas: {}, amplo: false };
  if (GLOBAL.some((r) => r.test(c))) item.tipo = 'global';
  else if (/\.spec\.ts$|^specs\/|^docs\/|\.md$|^\.github\/|^tools\/|^e2e\//.test(c)) item.tipo = 'ignorado';
  else if (/translations-i18n/.test(c)) item.tipo = 'traducao';
  else {
    const seed = tsSet.has(abs) ? abs : owner.get(abs);
    if (!seed) item.tipo = fs.existsSync(abs) ? 'sem-dono' : 'removido';
    else {
      item.tipo = 'codigo';
      for (const [r, cad] of rotasDe(seed)) item.rotas[r] = cad;
    }
  }
  item.amplo = Object.keys(item.rotas).length > MAX_ROTAS_AMPLO;
  saida.arquivos.push(item);
}
if (keys.length) {
  const corpus = [...tsFiles.map((f) => [f, info.get(f).sf.text]), ...htmlFiles.map((f) => [f, fs.readFileSync(f, 'utf8')])];
  for (const k of keys) {
    const re = new RegExp(`['"\`]${esc(k)}['"\`]`);
    const usos = corpus.filter(([, t]) => re.test(t)).map(([f]) => (f.endsWith('.html') ? owner.get(f) : f)).filter(Boolean);
    const rotasK = {};
    for (const u of new Set(usos)) for (const [r, cad] of rotasDe(u)) if (!rotasK[r]) rotasK[r] = [`chave ${k}`, ...cad];
    saida.chaves.push({ chave: k, usos: [...new Set(usos)].map(rel), rotas: rotasK, amplo: Object.keys(rotasK).length > MAX_ROTAS_AMPLO });
  }
}
const txt = JSON.stringify(saida, null, 1);
if (args.out) fs.writeFileSync(args.out, txt); else process.stdout.write(txt);
