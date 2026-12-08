locals {
  redis_scheme = var.redis_transit_encryption_enabled ? "rediss" : "redis"

  database_url = format(
    "postgresql://%s:%s@%s:%s/%s",
    var.db_username,
    urlencode(random_password.db.result),
    aws_db_instance.main.address,
    aws_db_instance.main.port,
    var.db_name,
  )

  redis_url = format(
    "%s://%s:6379/0",
    local.redis_scheme,
    aws_elasticache_replication_group.main.primary_endpoint_address,
  )

  # Populated out of band (console, CLI or CI) — Terraform only creates the
  # container so the ARN is stable and referenceable from task definitions.
  app_secret_placeholder_keys = [
    "JWT_SECRET",
    "OAUTH_STATE_SECRET",
    "ENCRYPTION_KEY",
    "STRIPE_SECRET_KEY",
    "STRIPE_WEBHOOK_SECRET",
    "RESEND_API_KEY",
    "ANTHROPIC_API_KEY",
    "SENTRY_DSN",
    "GOOGLE_CLIENT_ID",
    "GOOGLE_CLIENT_SECRET",
    "YOUTUBE_CLIENT_ID",
    "YOUTUBE_CLIENT_SECRET",
    "INSTAGRAM_CLIENT_ID",
    "INSTAGRAM_CLIENT_SECRET",
    "LINKEDIN_CLIENT_ID",
    "LINKEDIN_CLIENT_SECRET",
    "AUTH_SECRET",
    "AUTH_GOOGLE_ID",
    "AUTH_GOOGLE_SECRET",
  ]
}

resource "aws_secretsmanager_secret" "database_url" {
  name                    = "${var.name}/database-url"
  description             = "Postgres connection string, derived from the RDS instance."
  recovery_window_in_days = 7

  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "database_url" {
  secret_id     = aws_secretsmanager_secret.database_url.id
  secret_string = local.database_url
}

resource "aws_secretsmanager_secret" "redis_url" {
  name                    = "${var.name}/redis-url"
  description             = "Redis connection string, derived from the ElastiCache replication group."
  recovery_window_in_days = 7

  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "redis_url" {
  secret_id     = aws_secretsmanager_secret.redis_url.id
  secret_string = local.redis_url
}

# Application secrets. Terraform seeds empty placeholder keys once; real values
# are written outside Terraform so they never land in state or a plan diff.
resource "aws_secretsmanager_secret" "app" {
  name                    = "${var.name}/app"
  description             = "Application secrets. Values are managed outside Terraform — see infra/README.md."
  recovery_window_in_days = 7

  tags = var.tags
}

resource "aws_secretsmanager_secret_version" "app" {
  secret_id     = aws_secretsmanager_secret.app.id
  secret_string = jsonencode({ for key in local.app_secret_placeholder_keys : key => "" })

  lifecycle {
    ignore_changes = [secret_string]
  }
}
