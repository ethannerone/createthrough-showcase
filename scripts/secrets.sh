#!/usr/bin/env bash
#
# Read and update the application secret in AWS Secrets Manager.
#
# Terraform creates the secret with empty placeholder keys and then ignores its
# contents, so real values never enter Terraform state or a plan diff. This
# script is how they get in.
#
#   ./scripts/secrets.sh get
#   ./scripts/secrets.sh set LINKEDIN_CLIENT_ID=xxx LINKEDIN_CLIENT_SECRET=yyy
#   ./scripts/secrets.sh edit
#   ./scripts/secrets.sh missing
#
# `set` merges: keys you don't mention keep their current values.
# After changing secrets, restart the services so tasks pick them up:
#   aws ecs update-service --cluster "$PROJECT" --service "$PROJECT-api" --force-new-deployment
#
set -euo pipefail

PROJECT="${PROJECT:-createthrough-prod}"
SECRET_ID="${SECRET_ID:-$PROJECT/app}"
export AWS_PAGER=""

usage() { sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 1; }

for tool in aws jq; do
  command -v "$tool" >/dev/null 2>&1 || {
    echo "error: '$tool' is not installed or not on PATH." >&2
    echo "This script talks to AWS Secrets Manager and cannot report anything useful without it." >&2
    exit 1
  }
done

# Fetch into a variable and prove it is JSON before anything interprets it.
# Piping the fetch straight into jq lets a failed call reach a downstream
# default (`|| echo "(none)"`) and print a reassuring answer about a secret
# that was never actually read.
fetch() {
  local json
  if ! json=$(aws secretsmanager get-secret-value --secret-id "$SECRET_ID" \
                --query SecretString --output text 2>&1); then
    echo "error: could not read secret '$SECRET_ID':" >&2
    printf '%s\n' "$json" >&2
    exit 1
  fi
  if ! printf '%s' "$json" | jq empty >/dev/null 2>&1; then
    echo "error: secret '$SECRET_ID' did not come back as JSON — refusing to guess." >&2
    exit 1
  fi
  printf '%s' "$json"
}

case "${1:-}" in
  get)
    fetch | jq .
    ;;

  missing)
    # Which keys are still empty — i.e. what is left to fill in.
    empty_keys=$(fetch | jq -r 'to_entries | map(select(.value == "")) | .[].key')
    if [ -n "$empty_keys" ]; then
      printf '%s\n' "$empty_keys" | sed 's/^/  /'
    else
      echo "  (none — every key has a value)"
    fi
    ;;

  set)
    shift
    [ "$#" -gt 0 ] || usage
    current=$(fetch)
    for pair in "$@"; do
      key="${pair%%=*}"
      value="${pair#*=}"
      if [ "$key" = "$pair" ]; then
        echo "error: expected KEY=value, got '$pair'" >&2
        exit 1
      fi
      # --arg keeps the value opaque: no shell or jq interpretation of its
      # contents, which matters for secrets containing quotes or slashes.
      current=$(printf '%s' "$current" | jq --arg k "$key" --arg v "$value" '.[$k] = $v')
      echo "set $key"
    done
    printf '%s' "$current" \
      | aws secretsmanager put-secret-value --secret-id "$SECRET_ID" \
          --secret-string file:///dev/stdin --query VersionId --output text
    echo "saved. restart the services to pick the values up."
    ;;

  edit)
    tmp=$(mktemp -t ct-secrets.XXXXXX.json)
    # Keep the plaintext out of the repo and remove it whatever happens next.
    trap 'rm -f "$tmp"' EXIT INT TERM
    fetch | jq . > "$tmp"
    "${EDITOR:-vi}" "$tmp"
    jq empty "$tmp" || { echo "not valid JSON — nothing saved" >&2; exit 1; }
    aws secretsmanager put-secret-value --secret-id "$SECRET_ID" \
      --secret-string "file://$tmp" --query VersionId --output text
    echo "saved. restart the services to pick the values up."
    ;;

  *)
    usage
    ;;
esac
