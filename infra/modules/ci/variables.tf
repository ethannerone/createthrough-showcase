variable "create_oidc_provider" {
  type        = bool
  description = "Create the GitHub Actions OIDC provider. Set false if the account already has one — there can be only one per account."
  default     = true
}

variable "github_oidc_thumbprints" {
  type        = list(string)
  description = "Certificate thumbprints for the GitHub Actions OIDC provider. AWS has not verified these for well-known CAs since 2023, but an empty list is still rejected by some paths, so the published GitHub values are set explicitly."
  default = [
    "6938fd4d98bab03faadb97b34396831e3780aea1",
    "1c58a3a8518e8759bf075b76b750d4f2df264fcd",
  ]
}

variable "ecr_repositories" {
  type        = list(string)
  description = "ECR repository names to create, one per container image."
  default     = ["api", "web"]
}

variable "github_repository" {
  type        = string
  description = "GitHub repository allowed to assume the deploy role, as owner/name."

  validation {
    condition     = can(regex("^[A-Za-z0-9._-]+/[A-Za-z0-9._-]+$", var.github_repository))
    error_message = "github_repository must be in owner/name form, e.g. ethannerone/throughline."
  }
}

variable "github_repository_id" {
  type        = string
  description = "Numeric GitHub repository ID. GitHub mints OIDC subjects in the immutable form repo:owner@ownerid/name@repoid:..., so matching on names alone fails. Find it with: gh api repos/OWNER/NAME --jq .id"
  default     = ""
}

variable "github_repository_owner_id" {
  type        = string
  description = "Numeric GitHub owner ID, the other half of the immutable subject claim. Find it with: gh api users/OWNER --jq .id"
  default     = ""
}

variable "github_subjects" {
  type        = list(string)
  description = "OIDC subject patterns allowed to assume the role, relative to the repository. Defaults to pushes on main only."
  default     = ["ref:refs/heads/main"]
}

variable "name" {
  type        = string
  description = "Name prefix applied to CI resources."
}

variable "tags" {
  type        = map(string)
  description = "Tags applied to all resources in this module."
  default     = {}
}
