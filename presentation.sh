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
# Only an explicit launcher option selects simulated weights.
export SDSS_AI_MODE=cloudflare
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
# The runtime supplies PostgreSQL, Node, offline packages and the private
# connection guard. Application code and AI settings belong to this checkout.
export E="$R/helpers"
source "$E/env.sh"
cd "$root"
profile="$HOME/.config/ssdss/presentation-schema"
if [[ $# == 0 || ( $# == 1 && $1 == resume ) ]]; then
  if [[ ! -r $profile ]]; then
    echo "Missing private presentation selector. See README.md for resume setup."
    exit 1
  fi
  schema=$(<"$profile")
  [[ "$schema" =~ ^sdss_demo_[0-9a-f]{32}$ ]] || { echo "Invalid presentation selector. Nothing changed."; exit 1; }
  set -- "$schema"
fi
runtime="$HOME/.local/share/ssdss"
lock=$(sha256sum backend/requirements-lock.txt | cut -d' ' -f1)
venv="$runtime/venv-$lock"
if [[ ! -f $venv/.ready ]]; then
  mkdir -p "$runtime/wheels"
  python -m venv "$venv"
  "$venv/bin/python" -m pip install --no-index --find-links="$R/wheelhouse" --find-links="$runtime/wheels" \
    -r backend/requirements-lock.txt || { echo "Missing locked offline dependencies. See README.md."; exit 1; }
  "$venv/bin/python" -m pip check
  touch "$venv/.ready"
fi
export PATH="$venv/bin:$PATH"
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
# Signal handlers stop only children launched here. Keep an existing cluster running.
if [[ $SDSS_AI_MODE == cloudflare && $1 != reset ]]; then
  (cd "$root/backend" && python - <<'CHECK'
import cloudflare_ai
try:
    cloudflare_ai.settings()
except cloudflare_ai.AIConnectionError as exc:
    raise SystemExit(str(exc)) from None
CHECK
  )
fi
started=false
work=$(mktemp -d "$R/presentation.XXXXXXXX")
cleanup(){
  if [[ -n ${web:-} ]]; then kill "$web" 2>/dev/null || true; fi
  if [[ -n ${api:-} ]]; then kill "$api" 2>/dev/null || true; fi
  if [[ -n ${web:-} ]]; then wait "$web" 2>/dev/null || true; fi
  if [[ -n ${api:-} ]]; then wait "$api" 2>/dev/null || true; fi
  if [[ "$started" == true ]]; then pg_ctl -D "$R/data" -m fast -w stop; fi
}
trap cleanup EXIT
trap 'exit 130' INT
trap 'exit 143' TERM HUP
for port in 8000 5175; do
  test -z "$(ss -Hltn "sport = :$port")" || { echo "Port $port already in use"; exit 1; }
done
if ! pg_ctl -D "$R/data" status >/dev/null; then
  # Never take ownership of another instance or point Vite at a remote API.
  if [[ -n $(ss -Hltn 'sport = :55494') ]]; then
    echo "The presentation database port is occupied by a different service."
    exit 1
  fi
  bash "$E/restart.sh" > "$work/database.log"
  started=true
fi
guard
mkdir "$work/frontend"
cd "$root/frontend"
cp -r src public package.json package-lock.json tsconfig.json vite.config.js index.html "$work/frontend/"
cd "$work/frontend"
# Do not share backend or database settings with Node, npm or Vite.
frontend_env=(env -i "HOME=$HOME" "PATH=$PATH" "LD_LIBRARY_PATH=${LD_LIBRARY_PATH:-}")
"${frontend_env[@]}" npm ci --offline --no-audit --no-fund
"${frontend_env[@]}" npm run build > "$work/build.log" || { cat "$work/build.log"; exit 1; }
cd "$root/backend"
case "$1" in
  reset)
    python demo.py reset | tee "$work/start.txt"
    schema=$(awk '/^Start or resume this presentation/{print $NF}' "$work/start.txt")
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
cd "$work/frontend"
"${frontend_env[@]}" node node_modules/vite/bin/vite.js preview --host 127.0.0.1 --port 5175 --strictPort &
web=$!
for i in {1..60}; do
  if curl -fsS http://127.0.0.1:5175/api/health >/dev/null 2>&1; then
    echo "Open http://127.0.0.1:5175/#/pricing · Ctrl+C stops the presentation"
    echo "AI mode: ${SDSS_AI_MODE:-cloudflare} (payments remain simulated)"
    echo "Administrator login: demo-admin at http://127.0.0.1:5175/#/revenue"
    echo "For private password recovery, run bash presentation.sh recover-user USERNAME in another terminal."
    if [[ -r $profile && $(<"$profile") == "$schema" ]]; then
      echo "Resume with bash presentation.sh resume"
    else
      echo "Resume with bash presentation.sh $schema"
    fi
    wait -n "$api" "$web"
    exit $?
  fi
  sleep .5
done
echo "Presentation did not become ready."
exit 1
