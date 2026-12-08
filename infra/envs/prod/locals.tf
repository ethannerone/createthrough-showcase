locals {
  common_tags = {
    Project     = var.name
    Environment = "prod"
    ManagedBy   = "terraform"
  }

  app_url = "https://${var.domain_name}"
  api_url = "https://api.${var.domain_name}"

  # Secrets Manager JSON keys are addressed as <arn>:<key>:: in task definitions.
  app_secret = { for key in module.data.app_secret_keys : key => "${module.data.app_secret_arn}:${key}::" }

  # Shared by the API, worker and beat containers — all run the same image.
  backend_environment = {
    ENVIRONMENT             = "production"
    APP_URL                 = local.app_url
    API_URL                 = local.api_url
    CORS_ORIGINS            = "${local.app_url},https://www.${var.domain_name}"
    MIN_PASSWORD_LENGTH     = "12"
    EMAIL_FROM              = var.email_from
    STRIPE_PREMIUM_PRICE_ID = var.stripe_premium_price_id
    STRIPE_TEAM_PRICE_ID    = var.stripe_team_price_id
  }

  backend_secrets = {
    DATABASE_URL            = module.data.database_url_secret_arn
    REDIS_URL               = module.data.redis_url_secret_arn
    JWT_SECRET              = local.app_secret["JWT_SECRET"]
    OAUTH_STATE_SECRET      = local.app_secret["OAUTH_STATE_SECRET"]
    ENCRYPTION_KEY          = local.app_secret["ENCRYPTION_KEY"]
    STRIPE_SECRET_KEY       = local.app_secret["STRIPE_SECRET_KEY"]
    STRIPE_WEBHOOK_SECRET   = local.app_secret["STRIPE_WEBHOOK_SECRET"]
    RESEND_API_KEY          = local.app_secret["RESEND_API_KEY"]
    ANTHROPIC_API_KEY       = local.app_secret["ANTHROPIC_API_KEY"]
    SENTRY_DSN              = local.app_secret["SENTRY_DSN"]
    GOOGLE_CLIENT_ID        = local.app_secret["GOOGLE_CLIENT_ID"]
    GOOGLE_CLIENT_SECRET    = local.app_secret["GOOGLE_CLIENT_SECRET"]
    YOUTUBE_CLIENT_ID       = local.app_secret["YOUTUBE_CLIENT_ID"]
    YOUTUBE_CLIENT_SECRET   = local.app_secret["YOUTUBE_CLIENT_SECRET"]
    INSTAGRAM_CLIENT_ID     = local.app_secret["INSTAGRAM_CLIENT_ID"]
    INSTAGRAM_CLIENT_SECRET = local.app_secret["INSTAGRAM_CLIENT_SECRET"]
    LINKEDIN_CLIENT_ID      = local.app_secret["LINKEDIN_CLIENT_ID"]
    LINKEDIN_CLIENT_SECRET  = local.app_secret["LINKEDIN_CLIENT_SECRET"]
  }

  # With no NAT gateway there is no private egress, so the tasks themselves must
  # sit in public subnets to reach ECR, Secrets Manager and the platform APIs.
  # Inbound is still restricted to the ALB security group either way.
  task_subnet_ids  = var.enable_nat_gateway ? module.network.private_subnet_ids : module.network.public_subnet_ids
  assign_public_ip = !var.enable_nat_gateway

  api_image = "${module.ci.ecr_repository_urls["api"]}:${var.image_tag}"
  web_image = "${module.ci.ecr_repository_urls["web"]}:${var.image_tag}"
}
