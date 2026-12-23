#!/usr/bin/env bash
# Convenience launcher for the private Stage 1 Ubuntu environment on this workstation.
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")" && pwd)
# WSL NAT cannot always use a proxy bound to the Windows loopback interface.
if [[ ${1:-} == --windows-https ]]; then
  export SDSS_AI_TRANSPORT=windows
  shift
fi
# A file path keeps local credentials out of the worktree and command history.
case "${1:-}" in
  --cloudflare-file)
    [[ $# == 3 && -f $2 && -r $2 ]] || { echo "Pass a readable backend settings file and schema name."; exit 1; }
    export SDSS_AI_MODE=cloudflare
    SDSS_AI_SETTINGS_FILE=$(realpath -- "$2")
    export SDSS_AI_SETTINGS_FILE
    shift 2 ;;
  --offline) export SDSS_AI_MODE=offline; shift ;;
esac
export R="$HOME/sdss-stage1-20261221T072235Z"
test -f "$R/helpers/env.sh" || { echo "Stage 1 environment unavailable. See the portable README instructions."; exit 1; }
export E="$(mktemp -d "$R/presentation.XXXXXXXX")"
cp "$R"/helpers/*.sh "$E/"
source "$E/env.sh"
# Recovery can run alongside the existing server. Identify its exact schema,
# never the most recent directory (which could belong to a different rehearsal).
if [[ ${1:-} == recover-admin || ${1:-} == recover-user ]]; then
  if [[ $1 == recover-admin && $# == 1 ]]; then
    account=demo-admin
  elif [[ $1 == recover-user && $# == 2 ]]; then
    account=$2
  else
    echo "Use recover-admin or recover-user followed by one demo username."
    exit 1
  fi
  # guard contains two checks. Keep errexit active for both.
  guard
  cd "$root/backend"
  pid=$(ss -Hltnp 'sport = :8000' | sed -nE 's/.*127\.0\.0\.1:8000 .*pid=([0-9]+),.*/\1/p')
  if [[ ! "$pid" =~ ^[0-9]+$ || ! "/proc/$pid/cwd" -ef "$PWD" ]]; then
    echo "No running presentation from this repository on port 8000."
    exit 1
  fi
  mapfile -d '' -t argv < "/proc/$pid/cmdline"
  if [[ ${#argv[@]} != 4 || ${argv[1]} != demo.py || ${argv[2]} != serve || ! ${argv[3]} =~ ^sdss_demo_[0-9a-f]{32}$ ]]; then
    echo "The running server is not a recognized demo. Nothing was changed."
    exit 1
  fi
  exec python demo.py recover-user "${argv[3]}" "$account"
fi
if [[ ${1:-} != reset && ! ${1:-} =~ ^sdss_demo_[0-9a-f]{32}$ ]]; then
  echo "Pass the schema name to resume, recover-user USERNAME or recover-admin to recover access, or reset for a new demo."
  exit 1
fi
started=false
cleanup(){
  if [[ -n ${web:-} ]]; then kill "$web" 2>/dev/null || true; fi
  if [[ -n ${api:-} ]]; then kill "$api" 2>/dev/null || true; fi
  if [[ "$started" == true ]]; then pg_ctl -D "$R/data" -m fast -w stop; fi
}
trap cleanup EXIT
for port in 8000 5175; do
  test -z "$(ss -Hltn "sport = :$port")" || { echo "Port $port already in use"; exit 1; }
done
if ! pg_ctl -D "$R/data" status >/dev/null; then
  bash "$E/restart.sh"
  started=true
fi
guard
mkdir "$E/frontend"
cd "$root/frontend"
cp -r src public package.json package-lock.json tsconfig.json vite.config.js index.html "$E/frontend/"
cd "$E/frontend"
npm ci --offline --no-audit --no-fund
npm run build > "$E/build.log" || { cat "$E/build.log"; exit 1; }
cd "$root/backend"
case "$1" in
  reset)
    python demo.py reset | tee "$E/start.txt"
    schema=$(awk '/^Start or resume this presentation/{print $NF}' "$E/start.txt")
    ;;
  sdss_demo_*) schema=$1 ;;
  *) echo "Use reset or the schema name from a previous presentation."; exit 1 ;;
esac
[[ "$schema" =~ ^sdss_demo_[0-9a-f]{32}$ ]] || exit 1
python demo.py serve "$schema" &
api=$!
for i in {1..100}; do
  kill -0 "$api" 2>/dev/null || { echo "API failed to start."; exit 1; }
  if curl -fsS http://127.0.0.1:8000/api/health >/dev/null 2>&1; then break; fi
  sleep .5
done
curl -fsS http://127.0.0.1:8000/api/health >/dev/null
cd "$E/frontend"
node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5175 --strictPort &
web=$!
for i in {1..60}; do
  if curl -fsS http://127.0.0.1:5175/api/health >/dev/null 2>&1; then
    echo "Open http://127.0.0.1:5175/#/pricing · Ctrl+C stops the presentation"
    echo "AI mode: ${SDSS_AI_MODE:-cloudflare} (payments remain simulated)"
    echo "Administrator login: demo-admin at http://127.0.0.1:5175/#/revenue"
    echo "For private password recovery, run bash presentation.sh recover-user USERNAME in another terminal."
    echo "Resume with bash presentation.sh $schema"
    wait -n "$api" "$web"
    exit $?
  fi
  sleep .5
done
echo "Presentation did not become ready."
exit 1
