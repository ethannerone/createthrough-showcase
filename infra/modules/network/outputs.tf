output "alb_security_group_id" {
  description = "Security group to attach to the application load balancer."
  value       = aws_security_group.alb.id
}

output "ecs_security_group_id" {
  description = "Security group to attach to Fargate tasks."
  value       = aws_security_group.ecs.id
}

output "private_subnet_ids" {
  description = "Private subnet IDs for Fargate tasks, RDS and ElastiCache."
  value       = aws_subnet.private[*].id
}

output "public_subnet_ids" {
  description = "Public subnet IDs for the application load balancer."
  value       = aws_subnet.public[*].id
}

output "rds_security_group_id" {
  description = "Security group to attach to the RDS instance."
  value       = aws_security_group.rds.id
}

output "redis_security_group_id" {
  description = "Security group to attach to the ElastiCache replication group."
  value       = aws_security_group.redis.id
}

output "vpc_id" {
  description = "ID of the VPC."
  value       = aws_vpc.main.id
}
