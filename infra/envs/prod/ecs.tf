resource "aws_ecs_cluster" "main" {
  name = var.name

  setting {
    name  = "containerInsights"
    value = "disabled"
  }

  tags = local.common_tags
}

# Both providers must be attached to the cluster before a service can reference
# FARGATE_SPOT in a capacity provider strategy.
resource "aws_ecs_cluster_capacity_providers" "main" {
  cluster_name       = aws_ecs_cluster.main.name
  capacity_providers = ["FARGATE", "FARGATE_SPOT"]

  default_capacity_provider_strategy {
    capacity_provider = "FARGATE"
    weight            = 1
  }
}

data "aws_iam_policy_document" "ecs_tasks_assume_role" {
  statement {
    effect  = "Allow"
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["ecs-tasks.amazonaws.com"]
    }
  }
}

resource "aws_iam_role" "execution" {
  name               = "${var.name}-ecs-execution"
  description        = "Pulls images from ECR, reads secrets and writes container logs."
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json

  tags = local.common_tags
}

resource "aws_iam_role_policy_attachment" "execution_managed" {
  role       = aws_iam_role.execution.name
  policy_arn = "arn:aws:iam::aws:policy/service-role/AmazonECSTaskExecutionRolePolicy"
}

data "aws_iam_policy_document" "execution_secrets" {
  statement {
    sid       = "ReadApplicationSecrets"
    effect    = "Allow"
    actions   = ["secretsmanager:GetSecretValue"]
    resources = module.data.secret_arns
  }
}

resource "aws_iam_role_policy" "execution_secrets" {
  name   = "read-secrets"
  role   = aws_iam_role.execution.id
  policy = data.aws_iam_policy_document.execution_secrets.json
}

# The application makes no AWS API calls today. The role exists so tasks have a
# stable identity to grant S3 media uploads to later.
resource "aws_iam_role" "task" {
  name               = "${var.name}-ecs-task"
  description        = "Identity assumed by application code inside the container."
  assume_role_policy = data.aws_iam_policy_document.ecs_tasks_assume_role.json

  tags = local.common_tags
}

# ECS Exec channel. The database is in private subnets with no NAT and no bastion,
# so a shell in a running task is the only operational path to it.
data "aws_iam_policy_document" "task_exec_channel" {
  statement {
    effect = "Allow"

    actions = [
      "ssmmessages:CreateControlChannel",
      "ssmmessages:CreateDataChannel",
      "ssmmessages:OpenControlChannel",
      "ssmmessages:OpenDataChannel",
    ]

    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "task_exec_channel" {
  name   = "${var.name}-ecs-exec"
  role   = aws_iam_role.task.id
  policy = data.aws_iam_policy_document.task_exec_channel.json
}

module "api" {
  source = "../../modules/ecs-service"

  name        = "${var.name}-api"
  cluster_arn = aws_ecs_cluster.main.arn
  image       = local.api_image

  cpu    = var.api_cpu
  memory = var.api_memory

  container_port    = 8000
  target_group_arn  = module.edge.api_target_group_arn
  health_check_path = "/health"

  environment = local.backend_environment
  secrets     = local.backend_secrets

  subnet_ids         = local.task_subnet_ids
  assign_public_ip   = local.assign_public_ip
  security_group_ids = [module.network.ecs_security_group_id]
  execution_role_arn = aws_iam_role.execution.arn
  task_role_arn      = aws_iam_role.task.arn

  enable_execute_command = true

  enable_autoscaling = true
  min_capacity       = 1
  max_capacity       = 3

  tags = local.common_tags
}

module "web" {
  source = "../../modules/ecs-service"

  name        = "${var.name}-web"
  cluster_arn = aws_ecs_cluster.main.arn
  image       = local.web_image

  cpu    = 256
  memory = 512

  container_port    = 3000
  target_group_arn  = module.edge.web_target_group_arn
  health_check_path = "/api/health"

  environment = {
    NODE_ENV = "production"

    # Server-side fetches inside the VPC still go through the public API host so
    # that NextAuth callback URLs and CORS stay consistent.
    API_URL         = local.api_url
    AUTH_URL        = local.app_url
    AUTH_TRUST_HOST = "true"
  }

  secrets = {
    AUTH_SECRET        = local.app_secret["AUTH_SECRET"]
    AUTH_GOOGLE_ID     = local.app_secret["AUTH_GOOGLE_ID"]
    AUTH_GOOGLE_SECRET = local.app_secret["AUTH_GOOGLE_SECRET"]
  }

  subnet_ids         = local.task_subnet_ids
  assign_public_ip   = local.assign_public_ip
  security_group_ids = [module.network.ecs_security_group_id]
  execution_role_arn = aws_iam_role.execution.arn
  task_role_arn      = aws_iam_role.task.arn

  enable_autoscaling = true
  min_capacity       = 1
  max_capacity       = 3

  tags = local.common_tags
}

module "worker" {
  source = "../../modules/ecs-service"

  name        = "${var.name}-worker"
  cluster_arn = aws_ecs_cluster.main.arn
  image       = local.api_image
  command     = ["celery", "-A", "celery_app", "worker", "--loglevel=info", "--concurrency=2"]

  # Safe on Spot: sync tasks retry, and an interrupted publish is reclaimed by
  # tasks.publish.reap_stalled_publishes rather than being stranded.
  use_fargate_spot = var.worker_use_fargate_spot

  cpu    = 512
  memory = 1024

  depends_on = [aws_ecs_cluster_capacity_providers.main]

  environment = local.backend_environment
  secrets     = local.backend_secrets

  subnet_ids         = local.task_subnet_ids
  assign_public_ip   = local.assign_public_ip
  security_group_ids = [module.network.ecs_security_group_id]
  execution_role_arn = aws_iam_role.execution.arn
  task_role_arn      = aws_iam_role.task.arn

  tags = local.common_tags
}

# Exactly one task: two beat schedulers would double-dispatch every scheduled
# post and every nightly sync.
module "beat" {
  source = "../../modules/ecs-service"

  name        = "${var.name}-beat"
  cluster_arn = aws_ecs_cluster.main.arn
  image       = local.api_image
  command     = ["celery", "-A", "celery_app", "beat", "--loglevel=info"]

  cpu           = 256
  memory        = 512
  desired_count = 1

  environment = local.backend_environment
  secrets     = local.backend_secrets

  subnet_ids         = local.task_subnet_ids
  assign_public_ip   = local.assign_public_ip
  security_group_ids = [module.network.ecs_security_group_id]
  execution_role_arn = aws_iam_role.execution.arn
  task_role_arn      = aws_iam_role.task.arn

  tags = local.common_tags
}

# Task definition only. CI runs it with `aws ecs run-task` before each deploy.
module "migrate" {
  source = "../../modules/ecs-service"

  name           = "${var.name}-migrate"
  cluster_arn    = aws_ecs_cluster.main.arn
  image          = local.api_image
  command        = ["alembic", "upgrade", "head"]
  create_service = false

  cpu    = 256
  memory = 512

  environment = local.backend_environment
  secrets     = local.backend_secrets

  subnet_ids         = local.task_subnet_ids
  assign_public_ip   = local.assign_public_ip
  security_group_ids = [module.network.ecs_security_group_id]
  execution_role_arn = aws_iam_role.execution.arn
  task_role_arn      = aws_iam_role.task.arn

  tags = local.common_tags
}
