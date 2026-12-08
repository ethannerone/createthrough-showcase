output "log_group_name" {
  description = "CloudWatch log group receiving this service's container logs."
  value       = aws_cloudwatch_log_group.main.name
}

output "service_name" {
  description = "Name of the ECS service, or null for task-definition-only modules."
  value       = one(aws_ecs_service.main[*].name)
}

output "task_definition_arn" {
  description = "ARN of the task definition revision Terraform last created."
  value       = aws_ecs_task_definition.main.arn
}

output "task_definition_family" {
  description = "Task definition family name, for CI deploys that register new revisions."
  value       = aws_ecs_task_definition.main.family
}
