output "billing_alerts" {
  description = "State of the budget and cost-anomaly alerts."
  value = join(" | ", [
    local.billing_alerts_enabled ? "budget -> ${var.alert_email}" : "DISABLED — set alert_email",
    local.anomaly_monitor_arn != "" ? "anomaly alerts on" : "anomaly alerts off — set existing_anomaly_monitor_arn",
  ])
}

output "api_url" {
  description = "Public base URL of the API. Register OAuth callbacks and the Stripe webhook against this host."
  value       = module.edge.api_url
}

output "app_secret_arn" {
  description = "Secrets Manager ARN to populate with application secrets before the first deploy."
  value       = module.data.app_secret_arn
}

output "app_url" {
  description = "Public base URL of the web application."
  value       = module.edge.app_url
}

output "cluster_name" {
  description = "ECS cluster name, for CI deploy commands."
  value       = aws_ecs_cluster.main.name
}

output "ecr_repository_urls" {
  description = "ECR repository URLs for the api and web images."
  value       = module.ci.ecr_repository_urls
}

output "github_actions_role_arn" {
  description = "Role ARN to set as the AWS_ROLE_ARN secret in GitHub Actions."
  value       = module.ci.github_actions_role_arn
}

output "migrate_task_definition_family" {
  description = "Task definition family CI invokes with ecs run-task to apply migrations."
  value       = module.migrate.task_definition_family
}

output "private_subnet_ids" {
  description = "Private subnet IDs, needed by CI when running the migration task."
  value       = module.network.private_subnet_ids
}

output "task_security_group_id" {
  description = "Task security group ID, needed by CI when running the migration task."
  value       = module.network.ecs_security_group_id
}
