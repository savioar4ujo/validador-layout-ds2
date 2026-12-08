#!/usr/bin/env bash
# Regera reference/menu.json a partir da árvore de menu do VRMasterAPIUsuario (origin/main).
# Uso: gerar-menu.sh <clone VRMasterAPIUsuario> <clone VRSuper> [container do VRSuper]
# Precisa: git, python3, docker e o container do front do VRSuper no ar (tem node, esbuild e acesso ao registro
# privado @vrsoftbr pelo .npmrc). Não altera os clones: lê origin/main com git show.
set -euo pipefail
USUARIO=${1:?clone do VRMasterAPIUsuario}; SUPER=${2:?clone do VRSuper}; C=${3:-vrsuper-gui}
DIR=$(cd "$(dirname "$0")" && pwd); REF="$DIR/../../reference"
T=$(mktemp -d); trap 'rm -rf "$T"; docker exec "$C" rm -rf /tmp/menu-gen >/dev/null 2>&1 || true' EXIT
git -C "$USUARIO" fetch -q origin main; git -C "$SUPER" fetch -q origin main
mkdir -p "$T/src/models" "$T/src/shared/interfaces"
git -C "$USUARIO" show origin/main:src/models/data-permissions.ts > "$T/src/models/data-permissions.ts"
git -C "$USUARIO" show origin/main:src/shared/interfaces/menu-permissions.interface.ts > "$T/src/shared/interfaces/menu-permissions.interface.ts"
ENUM=$(git -C "$USUARIO" show origin/main:package.json | python3 -I -c "import json,sys;print(json.load(sys.stdin)['dependencies']['@vrsoftbr/vrl-enum'].lstrip('^~'))")
cp "$DIR/dump-menu.ts" "$T/dump-menu.ts"
APP=$(docker inspect "$C" --format '{{range .Mounts}}{{if eq .Source "'"$(cd "$SUPER" && pwd)"'"}}{{.Destination}}{{end}}{{end}}')
APP=${APP:-/home/node/app}
docker exec "$C" sh -c "rm -rf /tmp/menu-gen && mkdir -p /tmp/menu-gen/node_modules/@vrsoftbr && cd $APP && npm pack @vrsoftbr/vrl-enum@$ENUM --silent --pack-destination /tmp/menu-gen >/dev/null && cd /tmp/menu-gen && tar xzf vrsoftbr-vrl-enum-$ENUM.tgz && mv package node_modules/@vrsoftbr/vrl-enum"
docker cp "$T/." "$C:/tmp/menu-gen/"
docker exec "$C" sh -c "cd /tmp/menu-gen && for f in dump-menu src/models/data-permissions src/shared/interfaces/menu-permissions.interface; do $APP/node_modules/.bin/esbuild \$f.ts --format=cjs --platform=node --outfile=\$f.js --log-level=error; done && node dump-menu.js" > "$T/menu-raw.json"
for l in pt-BR en-US; do git -C "$SUPER" show origin/main:src/assets/translations-i18n/frontend/$l.json > "$T/$l.json"; done
python3 -I "$DIR/montar-menu.py" "$T" "$REF" "$ENUM" "$(git -C "$USUARIO" rev-parse --short origin/main)" "$(git -C "$SUPER" rev-parse --short origin/main)"
