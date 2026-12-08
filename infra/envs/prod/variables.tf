variable "alert_email" {
  type        = string
  description = "Address for billing and cost-anomaly alerts. Leave empty to skip creating them — but don't; a new account with long-lived access keys should have something watching the spend."
  default     = ""
}

variable "anomaly_threshold_usd" {
  type        = number
  description = "Minimum dollar impact before a cost anomaly raises an alert. Low enough to catch a problem early, high enough that normal variance stays quiet."
  default     = 25
}

variable "existing_anomaly_monitor_arn" {
  type        = string
  description = "ARN of an existing Cost Explorer anomaly monitor to subscribe to. AWS permits only one SERVICE-dimensional monitor per account and creates a default one automatically, so set this to that monitor's ARN rather than trying to create a second. Find it with: aws ce get-anomaly-monitors --query 'AnomalyMonitors[].{Name:MonitorName,Arn:MonitorArn,Type:MonitorType}'"
  default     = ""
}

variable "budget_limit_usd" {
  type        = number
  description = "Monthly cost budget. Idle run rate is roughly $82, so this leaves headroom for traffic before it cries wolf."
  default     = 150
}

variable "api_cpu" {
  type        = number
  description = "CPU units for the API task. 256 is adequate for launch traffic; raise before a load spike rather than after."
  default     = 256
}

variable "api_memory" {
  type        = number
  description = "Memory (MiB) for the API task."
  default     = 512
}

variable "db_instance_class" {
  type        = string
  description = "RDS instance class."
  default     = "db.t4g.micro"
}

variable "db_multi_az" {
  type        = bool
  description = "Run the database with a standby in a second availability zone."
  default     = false
}

variable "domain_name" {
  type        = string
  description = "Apex domain for the application. Public DNS, not a secret."
  default     = "createthrough.com"
}

variable "enable_nat_gateway" {
  type        = bool
  description = "Run tasks in private subnets behind a NAT gateway. Costs about $34/month. When false, tasks run in public subnets with public IPs and the task security group is the only inbound control — acceptable pre-revenue, worth revisiting once there is meaningful user data."
  default     = false
}

variable "worker_use_fargate_spot" {
  type        = bool
  description = "Run the Celery worker on Fargate Spot, saving roughly 70% on it. Safe because sync tasks retry and an interrupted publish is reclaimed by the stalled-publish reaper rather than stranded."
  default     = true
}

variable "email_from" {
  type        = string
  description = "Sender for transactional email. The domain must be verified in Resend."
  default     = "CreateThrough <noreply@createthrough.com>"
}

variable "github_repository_id" {
  type        = string
  description = "Numeric GitHub repository ID, required because the OIDC subject claim uses immutable IDs rather than names."
  default     = "1373162556"
}

variable "github_repository_owner_id" {
  type        = string
  description = "Numeric GitHub owner ID, the other half of the immutable subject claim."
  default     = "125397148"
}

variable "github_repository" {
  type        = string
  description = "GitHub repository allowed to assume the deploy role, as owner/name. Public, not a secret."
  default     = "ethannerone/createthrough"
}

variable "image_tag" {
  type        = string
  description = "Container image tag to deploy. CI overrides this with the commit SHA; the ECS services ignore subsequent task definition changes so CI can roll forward independently."
  default     = "latest"
}

variable "name" {
  type        = string
  description = "Project name prefix for every resource."
  default     = "createthrough-prod"
}

variable "redis_node_type" {
  type        = string
  description = "ElastiCache node type."
  default     = "cache.t4g.micro"
}

variable "region" {
  type        = string
  description = "AWS region. The ACM certificate must be issued in the same region as the load balancer."
  default     = "us-east-1"
}

variable "stripe_premium_price_id" {
  type        = string
  description = "Stripe price ID for the Premium plan. Not a secret."
  default     = ""
}

variable "stripe_team_price_id" {
  type        = string
  description = "Stripe price ID for the Team plan. Not a secret."
  default     = ""
}

variable "db_deletion_protection" {
  type        = bool
  description = "RDS deletion protection. Set false in HCP Terraform and apply before queueing a destroy."
  default     = true
}
