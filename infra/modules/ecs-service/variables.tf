variable "assign_public_ip" {
  type        = bool
  description = "Assign a public IP to tasks. Leave false when running in private subnets behind a NAT gateway."
  default     = false
}

variable "cluster_arn" {
  type        = string
  description = "ARN of the ECS cluster to run this service in."
}

variable "command" {
  type        = list(string)
  description = "Container command override. Empty list uses the image's default CMD."
  default     = []
}

variable "create_service" {
  type        = bool
  description = "Create a long-running ECS service. Set false for run-to-completion task definitions such as database migrations, which CI invokes with ecs run-task."
  default     = true
}

variable "container_port" {
  type        = number
  description = "Port the container listens on. Only used when target_group_arn is set."
  default     = null
}

variable "cpu" {
  type        = number
  description = "Task CPU units (1024 = 1 vCPU)."
  default     = 256
}

variable "desired_count" {
  type        = number
  description = "Number of tasks to run."
  default     = 1
}

variable "enable_autoscaling" {
  type        = bool
  description = "Scale the service on average CPU utilization. Must stay false for singleton services such as Celery beat."
  default     = false
}

variable "environment" {
  type        = map(string)
  description = "Plain environment variables for the container."
  default     = {}
}

variable "execution_role_arn" {
  type        = string
  description = "IAM role ECS uses to pull images and read secrets."
}

variable "health_check_path" {
  type        = string
  description = "Path used by the container healthcheck. Null disables the container-level healthcheck."
  default     = null
}

variable "image" {
  type        = string
  description = "Fully qualified container image URI."
}

variable "log_retention_days" {
  type        = number
  description = "CloudWatch Logs retention for this service."
  default     = 30
}

variable "max_capacity" {
  type        = number
  description = "Maximum task count when autoscaling is enabled."
  default     = 3
}

variable "memory" {
  type        = number
  description = "Task memory in MiB. Must be a valid Fargate pairing with cpu."
  default     = 512
}

variable "min_capacity" {
  type        = number
  description = "Minimum task count when autoscaling is enabled."
  default     = 1
}

variable "name" {
  type        = string
  description = "Service name, also used for the log group and container name."
}

variable "secrets" {
  type        = map(string)
  description = "Environment variables sourced from Secrets Manager, as a map of variable name to secret ARN (optionally suffixed with :json-key::)."
  default     = {}
}

variable "security_group_ids" {
  type        = list(string)
  description = "Security groups to attach to the tasks."
}

variable "subnet_ids" {
  type        = list(string)
  description = "Subnets the tasks run in."
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources in this module."
  default     = {}
}

variable "use_fargate_spot" {
  type        = bool
  description = "Run this service on Fargate Spot, roughly 70% cheaper. Spot reclaims capacity with a two-minute warning, so only use it for work that can be safely interrupted and retried."
  default     = false
}

variable "target_group_arn" {
  type        = string
  description = "Target group to register tasks with. Null for services with no inbound traffic, such as the Celery worker and beat."
  default     = null
}

variable "task_role_arn" {
  type        = string
  description = "IAM role assumed by the application code inside the task."
  default     = null
}

variable "enable_execute_command" {
  type        = bool
  description = "Allow `aws ecs execute-command` to open a shell in running tasks. Requires ssmmessages permissions on the task role."
  default     = false
}
