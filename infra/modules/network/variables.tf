variable "az_count" {
  type        = number
  description = "Number of availability zones to spread subnets across."
  default     = 2

  validation {
    condition     = var.az_count >= 2
    error_message = "An ALB requires subnets in at least two availability zones."
  }
}

variable "cidr_block" {
  type        = string
  description = "IPv4 CIDR block for the VPC."
  default     = "10.20.0.0/16"
}

variable "name" {
  type        = string
  description = "Name prefix applied to all networking resources."
}

variable "enable_nat_gateway" {
  type        = bool
  description = "Provision NAT gateways so tasks can run in private subnets. When false, no private egress exists and compute must run in public subnets with public IPs — see run_tasks_in_public_subnets in the root module. Saves roughly $34/month."
  default     = true
}

variable "single_nat_gateway" {
  type        = bool
  description = "Route all private subnets through one NAT gateway. Saves roughly $35/month per AZ avoided, at the cost of the NAT being a single-AZ dependency."
  default     = true
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources in this module."
  default     = {}
}
