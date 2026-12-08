variable "api_subdomain" {
  type        = string
  description = "Subdomain serving the API. OAuth callback and Stripe webhook URLs are registered against this host."
  default     = "api"
}

variable "api_health_check_path" {
  type        = string
  description = "Health check path on the API target group."
  default     = "/health"
}

variable "create_hosted_zone" {
  type        = bool
  description = "Create the Route 53 hosted zone. Leave false when the domain was registered in Route 53, which creates the zone automatically."
  default     = false
}

variable "domain_name" {
  type        = string
  description = "Apex domain, e.g. trythroughline.com. The web app is served here and at www; the API at the api subdomain."
}

variable "name" {
  type        = string
  description = "Name prefix applied to edge resources."
}

variable "public_subnet_ids" {
  type        = list(string)
  description = "Public subnets for the load balancer."
}

variable "security_group_ids" {
  type        = list(string)
  description = "Security groups to attach to the load balancer."
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources in this module."
  default     = {}
}

variable "vpc_id" {
  type        = string
  description = "VPC the target groups live in."
}

variable "web_health_check_path" {
  type        = string
  description = "Health check path on the web target group."
  default     = "/api/health"
}
