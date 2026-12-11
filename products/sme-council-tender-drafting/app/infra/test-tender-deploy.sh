#!/usr/bin/env bash
# T-388: checks the tender deploy path without touching Azure. It compiles main.bicep and main.bicepparam locally
# (a Bicep CLI: `bicep` on PATH or `az bicep`; no login, no deployment, no what-if) and asserts on the ARM JSON.
#
#   bash infra/test-tender-deploy.sh [main.json main.parameters.json]
#
# With no arguments it builds into a temporary folder. CI passes the files it already compiled.
set -uo pipefail

here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$(cd "$here/../../../.." && pwd)"
app="$here/.."
wf="$root/.github/workflows/sme-council-tender-drafting-deploy.yml"
failed=0; passed=0
ok() { passed=$((passed + 1)); echo "ok   $1"; }
bad() { failed=$((failed + 1)); echo "FAIL $1"; }
check() { # description, jq filter that must be true, file
  if jq -e "$2" "$3" >/dev/null 2>&1; then ok "$1"; else bad "$1"; fi
}

if [ "$#" -eq 2 ]; then
  main=$1; params=$2
else
  tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
  if command -v bicep >/dev/null 2>&1; then B=(bicep); else B=(az bicep); fi
  # Defaults only: no environment variable is set, so no secret can be read here.
  (cd "$here" && env -i PATH="$PATH" HOME="${HOME:-/tmp}" "${B[@]}" build main.bicep --outfile "$tmp/main.json" 2>"$tmp/err1" \
    && env -i PATH="$PATH" HOME="${HOME:-/tmp}" "${B[@]}" build-params main.bicepparam --outfile "$tmp/main.parameters.json" 2>"$tmp/err2") \
    || { echo "bicep build failed"; cat "$tmp"/err* 2>/dev/null | grep -v BCP081; exit 2; }
  if grep -h "Error" "$tmp"/err* | grep -v BCP081 | grep -q .; then echo "bicep reported errors"; exit 2; fi
  main="$tmp/main.json"; params="$tmp/main.parameters.json"
fi
command -v jq >/dev/null || { echo "jq is required"; exit 2; }
P='.parameters'

# ---- parameter values the tender deploy uses ----
check "appName is tender" "$P.appName.value == \"tender\"" "$params"
check "image repo is acrstudioznp96r.azurecr.io/tender" "$P.image.value | startswith(\"acrstudioznp96r.azurecr.io/tender:\") or startswith(\"acrstudioznp96r.azurecr.io/tender@sha256:\")" "$params"
check "AI_WORKER_THREADS parameter is above 0 and at most 4 (config.py ge=0 le=4)" "$P.aiWorkerThreads.value > 0 and $P.aiWorkerThreads.value <= 4" "$params"
check "PARSE_WORKER_UID parameter is numeric, not root and not the app uid 10001" "($P.parseWorkerUid.value | test(\"^[0-9]+\$\")) and ($P.parseWorkerUid.value | tonumber) > 0 and $P.parseWorkerUid.value != \"10001\"" "$params"
check "AI deployment is gpt-5-mini by default" "$P.azureOpenAiDeployment.value == \"gpt-5-mini\"" "$params"
check "worker AI timeout and deadline are set and below the 600 s task lease" "$P.workerAiTimeoutSeconds.value < 600 and $P.workerAiDeadlineSeconds.value < 600" "$params"
check "database url parameters are empty at compile time (secrets come from the workflow)" "$P.databaseUrl.value == \"\" and $P.migrationDatabaseUrl.value == \"\" and $P.azureOpenAiApiKey.value == \"\" and $P.billingWebhookSecret.value == \"\" and $P.stripeSecretKey.value == \"\"" "$params"

# ---- names, built from appName ----
check "web app name is ca-<appName>" "(.variables.webName | contains(\"ca-{0}\") and contains(\"parameters('appName')\"))" "$main"
for n in "caj-:-migrate" "caj-:-purge" "caj-:-cancels" "id-:-app" "id-:-migrate"; do
  pre="${n%%:*}"; post="${n#*:}"
  want="$pre{0}$post"
  check "resource name format $want uses appName" "[.resources[] | select((.name | type) == \"string\") | select(.name | contains(\"$want\") and contains(\"parameters('appName')\"))] | length >= 1" "$main"
done
for r in migrate purge cancels; do
  check "caj-tender-$r resolves to a name of at most 32 characters" "(\"caj-\" + $P.appName.value + \"-$r\" | length) <= 32" "$params"
done
check "database identity names resolve to id-tender-app and id-tender-migrate" "[\"id-\" + $P.appName.value + \"-app\", \"id-\" + $P.appName.value + \"-migrate\"] == [\"id-tender-app\", \"id-tender-migrate\"]" "$params"

# ---- environment: the compiled template (Bicep inlines some variables, so search the whole text) ----
for v in AI_WORKER_THREADS WORKER_AI_TIMEOUT_SECONDS WORKER_AI_DEADLINE_SECONDS PARSE_WORKER_UID AI_PROVIDER AZURE_OPENAI_DEPLOYMENT; do
  check "template defines environment variable $v" "tostring | contains(\"'$v'\")" "$main"
done
check "AI_WORKER_THREADS is wired to the aiWorkerThreads parameter" "tostring | contains(\"'AI_WORKER_THREADS', 'value', string(parameters('aiWorkerThreads'))\")" "$main"
check "WORKER_AI_* are wired to their parameters" "tostring | (contains(\"'WORKER_AI_TIMEOUT_SECONDS', 'value', string(parameters('workerAiTimeoutSeconds'))\") and contains(\"'WORKER_AI_DEADLINE_SECONDS', 'value', string(parameters('workerAiDeadlineSeconds'))\"))" "$main"
check "PARSE_WORKER_UID is wired to the parseWorkerUid parameter" "tostring | contains(\"'PARSE_WORKER_UID', 'value', parameters('parseWorkerUid')\")" "$main"
check "the web app gets PARSE_WORKER_UID" "[.resources[] | select(.type == \"Microsoft.App/containerApps\") | tostring | contains(\"parseWorkerEnv\")] == [true]" "$main"
check "the three jobs never get PARSE_WORKER_UID or AI_WORKER_THREADS" "[.resources[] | select(.type == \"Microsoft.App/jobs\") | tostring | (contains(\"parseWorkerEnv\") or contains(\"PARSE_WORKER_UID\") or contains(\"AI_WORKER_THREADS\"))] == [false, false, false]" "$main"

# ---- jobs never run as root (T-388 gate M1): command replaces the ENTRYPOINT, so each job calls setpriv itself ----
check "every job's command is setpriv, not alembic or python" "[.resources[] | select(.type == \"Microsoft.App/jobs\") | .properties.template.containers[].command] == [[\"setpriv\"],[\"setpriv\"],[\"setpriv\"]]" "$main"
check "the job launcher drops to uid/gid 10001 with no capabilities and no_new_privs" "(.variables.noCapsLauncher | join(\" \")) == \"--reuid=10001 --regid=10001 --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs --\"" "$main"
check "every job's args use the launcher (and none still has its program as command)" "[.resources[] | select(.type == \"Microsoft.App/jobs\") | .properties.template.containers[].args | tostring | contains(\"noCapsLauncher\")] == [true,true,true]" "$main"
check "the jobs run the same programs as before (alembic upgrade head, app.maintenance purge and cancels)" "[.resources[] | select(.type == \"Microsoft.App/jobs\") | .properties.template.containers[].args | tostring] | (.[0] | contains(\"alembic\") and contains(\"upgrade\")) and (.[1] | contains(\"purge\")) and (.[2] | contains(\"cancels\"))" "$main"

# ---- no secret value inline ----
check "every environment entry that carries a secret uses secretRef, never a value" "[.variables | to_entries[] | select(.value | type == \"array\") | .value[] | select(type == \"object\" and has(\"name\") and (.name | test(\"KEY|SECRET|PASSWORD|DATABASE_URL|TOKEN\"))) | select(has(\"value\"))] | length == 0" "$main"
check "secure parameters are securestring with no non-empty default" "[.parameters | to_entries[] | select(.key | test(\"^(databaseUrl|migrationDatabaseUrl|azureOpenAiApiKey|billingWebhookSecret|stripeSecretKey)\$\")) | select(.value.type == \"securestring\" and ((.value.defaultValue // \"\") == \"\"))] | length == 5" "$main"
if grep -nE '(postgresql(\+psycopg)?://[^ ]*:[^@ ]+@|sk_(live|test)_[A-Za-z0-9]{8,}|whsec_[A-Za-z0-9]{8,}|AccountKey=|-----BEGIN)' "$here/main.bicep" "$here/main.bicepparam" "$wf" "$app/launch.sh" "$app/Dockerfile" >/dev/null 2>&1; then
  bad "no secret-shaped literal in main.bicep, main.bicepparam, the workflow, launch.sh or the Dockerfile"
else ok "no secret-shaped literal in main.bicep, main.bicepparam, the workflow, launch.sh or the Dockerfile"; fi

# ---- the image: a parser user exists, a parse broker (own uid 10003, two capabilities) starts workers as it, and the app drops to 10001 with no capabilities (T-403) ----
grep -qE 'useradd .*--uid 10002 parser|--uid 10002' "$app/Dockerfile" && ok "Dockerfile creates uid 10002 parser" || bad "Dockerfile creates uid 10002 parser"
grep -qE '^ENTRYPOINT \["/usr/local/bin/launch\.sh"\]' "$app/Dockerfile" && ok "Dockerfile entrypoint is launch.sh" || bad "Dockerfile entrypoint is launch.sh"
grep -qE '^exec setpriv --reuid=\$APP_UID --regid=\$APP_UID --init-groups --inh-caps=-all --bounding-set=-all --no-new-privs -- "\$@"$' "$app/launch.sh" && grep -q '^APP_UID=10001$' "$app/launch.sh" \
  && ok "launch.sh runs the app as uid 10001 with no capabilities (inheritable and bounding sets empty) and no_new_privs" || bad "launch.sh runs the app as uid 10001 with no capabilities (inheritable and bounding sets empty) and no_new_privs"
grep -q '^PARSER_UID=10002$' "$app/launch.sh" && grep -q '^BROKER_UID=10003$' "$app/launch.sh" \
  && grep -q 'BROKER_SETPRIV="--reuid=$BROKER_UID --regid=$BROKER_UID --clear-groups --inh-caps=-all,+setuid,+setgid --ambient-caps=-all,+setuid,+setgid --bounding-set=-all,+setuid,+setgid --no-new-privs"' "$app/launch.sh" \
  && grep -q 'env -i PATH=' "$app/launch.sh" && grep -q 'export PARSE_BROKER_SOCKET=.*PARSE_BROKER_UID=' "$app/launch.sh" \
  && ok "launch.sh starts the parse broker as its own uid 10003 with only CAP_SETUID and CAP_SETGID, no_new_privs and a minimal environment, and exports PARSE_BROKER_SOCKET and PARSE_BROKER_UID" \
  || bad "launch.sh starts the parse broker as its own uid 10003 with only CAP_SETUID and CAP_SETGID, no_new_privs and a minimal environment, and exports PARSE_BROKER_SOCKET and PARSE_BROKER_UID"
grep -q 'chown "$BROKER_UID:$APP_UID" "$DIR"' "$app/launch.sh" && grep -q 'chmod 2750 "$DIR"' "$app/launch.sh" && ok "launch.sh: socket directory owned 10003:10001, mode 2750" || bad "launch.sh: socket directory owned 10003:10001, mode 2750"
grep -qE 'useradd .*--uid 10003 parsebroker' "$app/Dockerfile" && ok "Dockerfile creates uid 10003 parsebroker" || bad "Dockerfile creates uid 10003 parsebroker"
[ -x "$app/launch.sh" ] && ok "launch.sh is executable" || bad "launch.sh is executable"

# ---- the workflow ----
python3 - "$wf" <<'PY' && ok "workflow: only workflow_dispatch, PRODUCT tender, DB tender, approval gate, OIDC login, no push/schedule" || bad "workflow: only workflow_dispatch, PRODUCT tender, DB tender, approval gate, OIDC login, no push/schedule"
import sys, yaml
w = yaml.safe_load(open(sys.argv[1]))
on = w.get(True, w.get("on"))
assert list(on.keys()) == ["workflow_dispatch"], on
assert "deploy_shared" not in on["workflow_dispatch"]["inputs"]
e = w["env"]
assert e["PRODUCT"] == "tender" and e["DB_NAME"] == "tender" and e["PRODUCT_DIR"] == "products/sme-council-tender-drafting/app"
assert e["DOCKERFILE"] == "products/sme-council-tender-drafting/app/Dockerfile"
text = open(sys.argv[1]).read()
assert "vars.STUDIO_AZURE_APPROVED" in text and "azure/login@" in text and "secrets.AZURE_CLIENT_ID" in text
assert "STARTER_" not in text and "environment:" not in text.replace("environment: ", "environment: ") or "      environment:" not in text
assert w["jobs"]["deploy"]["needs"] == "check" and "needs.check.outputs.go == 'true'" in str(w["jobs"]["deploy"]["if"])
PY
if command -v actionlint >/dev/null 2>&1; then
  actionlint -color=false "$wf" && ok "actionlint passes" || bad "actionlint passes"
fi

echo "$passed passed, $failed failed"
[ "$failed" -eq 0 ]
