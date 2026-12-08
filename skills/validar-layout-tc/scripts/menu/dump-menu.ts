import { dataPermission } from './src/models/data-permissions';
import { EMenuTypePermission, menu, subMenu, formulario } from '@vrsoftbr/vrl-enum';
const out: any[] = [];
function walk(n: any, path: any[], anc: number[]) {
  if (n.type === EMenuTypePermission.OPERATION) return;
  const depth = path.length;
  let seg = '';
  if (depth === 0) seg = menu.getPathRoute(n.value);
  else if (n.type === EMenuTypePermission.FORM) seg = formulario.getPathRoute(n.value);
  else seg = subMenu.getPathRoute(n.value);
  const p = [...path, { label: n.label, seg, value: n.value, form: n.type === EMenuTypePermission.FORM, single: !!n.singleMenuItem }];
  if (n.type === EMenuTypePermission.FORM) {
    const parentsSingle = p.slice(1, -1).some((x) => x.single);
    const segs = parentsSingle ? p.slice(0, -1).map((x) => x.seg) : p.map((x) => x.seg);
    out.push({ formulario: n.value, labels: p.map((x) => x.label), rota: '/' + segs.join('/'), paises: n.allowedCountries });
    return;
  }
  (n.children || []).forEach((c: any) => walk(c, p, anc));
  if (!n.children?.length && depth === 0) out.push({ formulario: null, labels: [n.label], rota: '/' + seg, paises: n.allowedCountries });
}
dataPermission(undefined).forEach((m) => walk(m, [], []));
process.stdout.write(JSON.stringify(out));
