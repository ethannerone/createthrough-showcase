output "ecr_registry" {
  description = "ECR registry hostname for docker login."
  value       = "${data.aws_caller_identity.current.account_id}.dkr.ecr.${data.aws_region.current.name}.amazonaws.com"
}

output "ecr_repository_urls" {
  description = "Map of repository key to full ECR repository URL."
  value       = { for key, repository in aws_ecr_repository.main : key => repository.repository_url }
}

output "github_actions_role_arn" {
  description = "Role ARN for the aws-actions/configure-aws-credentials step."
  value       = aws_iam_role.github_actions.arn
}
