#!/usr/bin/env bash
set -euo pipefail

model="gpt-6.2-sol"
effort="medium"
stream="false"
timeout_seconds=600

usage() {
  printf '%s\n' 'usage: codex-consult.sh [--model sol|astra|MODEL] [--effort low|medium|high|xhigh|max] [--stream] [--timeout SECONDS]'
  printf '%s\n' 'Reads a structured JSON handoff from stdin.'
}

while (($#)); do
  case "$1" in
    --model)
      [[ $# -ge 2 ]] || { usage >&2; exit 2; }
      case "$2" in
        sol) model="gpt-6.2-sol" ;;
        astra) model="gpt-6.2-astra" ;;
        gpt-6.2-sol|gpt-6.2-astra) model="$2" ;;
        *) printf 'codex-consult: unsupported model alias: %s\n' "$2" >&2; exit 2 ;;
      esac
      shift 2
      ;;
    --effort)
      [[ $# -ge 2 ]] || { usage >&2; exit 2; }
      case "$2" in
        low|medium|high|xhigh|max) effort="$2" ;;
        *) printf 'codex-consult: unsupported effort: %s\n' "$2" >&2; exit 2 ;;
      esac
      shift 2
      ;;
    --stream) stream="true"; shift ;;
    --timeout)
      [[ $# -ge 2 && "$2" =~ ^[1-9][0-9]*$ ]] || { printf '%s\n' 'codex-consult: timeout must be a positive integer' >&2; exit 2; }
      timeout_seconds="$2"
      shift 2
      ;;
    -h|--help) usage; exit 0 ;;
    *) printf 'codex-consult: unknown option: %s\n' "$1" >&2; usage >&2; exit 2 ;;
  esac
done

for dependency in jq curl git; do
  command -v "$dependency" >/dev/null 2>&1 || { printf 'codex-consult: missing dependency: %s\n' "$dependency" >&2; exit 127; }
done

repo_root="$(git rev-parse --show-toplevel 2>/dev/null || true)"
if [[ "$repo_root" != "$HOME/funda-interiit" ]]; then
  printf '%s\n' 'codex-consult: this helper is restricted to the funda-interiit repository' >&2
  exit 3
fi

handoff="$(cat)"
if ! jq -e '
  type == "object" and
  (.objective | type == "string" and length > 0) and
  (.files | type == "array") and
  (.constraints | type == "array") and
  (.acceptance_criteria | type == "array") and
  (.requested_output | type == "string" and length > 0)
' >/dev/null <<<"$handoff"; then
  printf '%s\n' 'codex-consult: handoff must contain objective, files[], constraints[], acceptance_criteria[], and requested_output' >&2
  exit 2
fi

proxy_url="${ANTHROPIC_BASE_URL:-http://127.0.0.1:8317}"
token="${ANTHROPIC_AUTH_TOKEN:-}"
if [[ -z "$token" && -r "$HOME/.claude/settings.json" ]]; then
  token="$(jq -r '.env.ANTHROPIC_AUTH_TOKEN // empty' "$HOME/.claude/settings.json")"
fi
if [[ -z "$token" ]]; then
  printf '%s\n' 'codex-consult: proxy authentication is unavailable (no token found)' >&2
  exit 4
fi

umask 077
work_dir="$(mktemp -d "${TMPDIR:-/tmp}/codex-consult.XXXXXX")"
trap 'rm -rf "$work_dir"' EXIT
request_file="$work_dir/request.json"
response_file="$work_dir/response.json"
curl_config="$work_dir/curl.conf"

jq -n \
  --arg model "$model" \
  --arg effort "$effort" \
  --argjson stream "$stream" \
  --argjson handoff "$handoff" \
  '{
    model: $model,
    reasoning_effort: $effort,
    stream: $stream,
    messages: [
      {
        role: "system",
        content: "You are an independent Codex engineering consultant. Analyze only the structured handoff. Do not claim you opened files or used tools. State assumptions, distinguish evidence from inference, and return the requested output concisely. Never repeat credentials or secrets."
      },
      {
        role: "user",
        content: ("Structured handoff:\n" + ($handoff | tojson))
      }
    ]
  }' >"$request_file"

cat >"$curl_config" <<EOF
url = "$proxy_url/v1/chat/completions"
header = "Authorization: Bearer $token"
header = "Content-Type: application/json"
connect-timeout = 3
max-time = $timeout_seconds
silent
show-error
EOF

printf '%s\n' '=== Codex consultation ==='
printf 'provider: %s\n' 'Codex via local CLIProxyAPI'
printf 'model: %s\n' "$model"
printf 'reasoning effort: %s\n' "$effort"
printf 'streaming: %s\n' "$stream"
printf '%s\n' '---'

if [[ "$stream" == "true" ]]; then
  set +e
  curl --config "$curl_config" --no-buffer --data-binary "@$request_file"
  curl_status=$?
  set -e
  if [[ $curl_status -ne 0 ]]; then
    printf '\ncodex-consult: streaming request failed (curl exit %s)\n' "$curl_status" >&2
    exit "$curl_status"
  fi
  printf '\n'
  exit 0
fi

http_code="$(curl --config "$curl_config" --output "$response_file" --write-out '%{http_code}' --data-binary "@$request_file")" || {
  status=$?
  if [[ $status -eq 28 ]]; then
    printf 'codex-consult: request timed out after %s seconds\n' "$timeout_seconds" >&2
  else
    printf 'codex-consult: proxy request failed (curl exit %s)\n' "$status" >&2
  fi
  exit "$status"
}

if [[ ! "$http_code" =~ ^2 ]]; then
  error_message="$(jq -r '.error.message // .message // "unknown proxy error"' "$response_file" 2>/dev/null || printf 'unknown proxy error')"
  printf 'codex-consult: proxy returned HTTP %s: %s\n' "$http_code" "$error_message" >&2
  exit 5
fi

answer="$(jq -r '.choices[0].message.content // empty' "$response_file")"
if [[ -z "$answer" ]]; then
  printf '%s\n' 'codex-consult: proxy returned no assistant text' >&2
  exit 6
fi
printf '%s\n' "$answer"
