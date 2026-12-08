output "app_secret_arn" {
  description = "ARN of the JSON secret holding application secrets. Individual keys are referenced as <arn>:<KEY>:: in task definitions."
  value       = aws_secretsmanager_secret.app.arn
}

output "app_secret_keys" {
  description = "Keys seeded into the application secret, for reference when populating values."
  value       = local.app_secret_placeholder_keys
}

output "database_url_secret_arn" {
  description = "ARN of the secret holding the Postgres connection string."
  value       = aws_secretsmanager_secret.database_url.arn
}

output "db_address" {
  description = "Hostname of the RDS instance."
  value       = aws_db_instance.main.address
}

output "db_identifier" {
  description = "Identifier of the RDS instance."
  value       = aws_db_instance.main.identifier
}

output "redis_primary_endpoint" {
  description = "Primary endpoint hostname of the ElastiCache replication group."
  value       = aws_elasticache_replication_group.main.primary_endpoint_address
}

output "redis_url_secret_arn" {
  description = "ARN of the secret holding the Redis connection string."
  value       = aws_secretsmanager_secret.redis_url.arn
}

output "secret_arns" {
  description = "All Secrets Manager ARNs the task execution role must be allowed to read."
  value = [
    aws_secretsmanager_secret.app.arn,
    aws_secretsmanager_secret.database_url.arn,
    aws_secretsmanager_secret.redis_url.arn,
  ]
}
