#!/usr/bin/env bash
# Open a shell in a running API task.
#
# The database sits in private subnets with no NAT gateway and no bastion, so
# this is the only path to it. Requires the AWS Session Manager plugin:
#   https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager-working-with-install-plugin.html
set -euo pipefail

CLUSTER="${CLUSTER:-createthrough-prod}"
SERVICE="${SERVICE:-createthrough-prod-api}"
REGION="${AWS_REGION:-us-east-1}"

TASK=$(aws ecs list-tasks \
  --cluster "$CLUSTER" \
  --service-name "$SERVICE" \
  --desired-status RUNNING \
  --region "$REGION" \
  --query 'taskArns[0]' --output text)

if [[ "$TASK" == "None" || -z "$TASK" ]]; then
  echo "No running task in $SERVICE." >&2
  exit 1
fi

echo "Task: ${TASK##*/}"

exec aws ecs execute-command \
  --cluster "$CLUSTER" \
  --task "$TASK" \
  --container "$SERVICE" \
  --region "$REGION" \
  --interactive \
  --command "${1:-/bin/sh}"
