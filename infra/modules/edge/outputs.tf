output "alb_dns_name" {
  description = "DNS name of the application load balancer."
  value       = aws_lb.main.dns_name
}

output "api_target_group_arn" {
  description = "Target group the API service registers with."
  value       = aws_lb_target_group.api.arn
}

output "api_url" {
  description = "Public base URL of the API."
  value       = "https://${local.api_fqdn}"
}

output "app_url" {
  description = "Public base URL of the web application."
  value       = "https://${var.domain_name}"
}

output "certificate_arn" {
  description = "ARN of the validated ACM certificate."
  value       = aws_acm_certificate_validation.main.certificate_arn
}

output "hosted_zone_id" {
  description = "Route 53 hosted zone serving the domain."
  value       = local.zone_id
}

output "web_target_group_arn" {
  description = "Target group the web service registers with."
  value       = aws_lb_target_group.web.arn
}
