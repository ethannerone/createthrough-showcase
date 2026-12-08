variable "db_allocated_storage" {
  type        = number
  description = "Initial storage in GiB for the RDS instance. Storage autoscaling raises this as needed."
  default     = 20
}

variable "db_engine_version" {
  type        = string
  description = "Postgres major version. Minor upgrades are applied automatically."
  default     = "16"
}

variable "db_instance_class" {
  type        = string
  description = "RDS instance class."
  default     = "db.t4g.micro"
}

variable "db_multi_az" {
  type        = bool
  description = "Run a standby in a second availability zone. Roughly doubles RDS cost; recommended once the app has paying users."
  default     = false
}

variable "db_name" {
  type        = string
  description = "Name of the initial database."
  default     = "app"
}

variable "db_username" {
  type        = string
  description = "Master username for the RDS instance."
  default     = "app"
}

variable "name" {
  type        = string
  description = "Name prefix applied to all data-tier resources."
}

variable "private_subnet_ids" {
  type        = list(string)
  description = "Private subnet IDs for the RDS and ElastiCache subnet groups."
}

variable "rds_security_group_id" {
  type        = string
  description = "Security group to attach to the RDS instance."
}

variable "redis_engine_version" {
  type        = string
  description = "Redis engine version. Must stay compatible with the default.redis7 parameter group."
  default     = "7.1"
}

variable "redis_node_type" {
  type        = string
  description = "ElastiCache node type."
  default     = "cache.t4g.micro"
}

variable "redis_security_group_id" {
  type        = string
  description = "Security group to attach to the ElastiCache replication group."
}

variable "redis_transit_encryption_enabled" {
  type        = bool
  description = "Enable TLS on Redis connections. Requires the application to use rediss:// URLs; Celery additionally needs ssl_cert_reqs configured. Off by default because the cluster is only reachable from the task security group inside the VPC."
  default     = false
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources in this module."
  default     = {}
}

variable "deletion_protection" {
  type        = bool
  description = "Block deletion of the RDS instance. Set false and apply before a destroy."
  default     = true
}
