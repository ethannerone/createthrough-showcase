resource "aws_db_subnet_group" "main" {
  name       = var.name
  subnet_ids = var.private_subnet_ids

  tags = merge(var.tags, { Name = var.name })
}

resource "random_password" "db" {
  length = 40
  # RDS rejects '/', '@', '"' and space in master passwords, and the value is
  # embedded in a URL, so restrict to characters that survive both.
  override_special = "-_.~"
}

resource "aws_db_instance" "main" {
  identifier     = var.name
  engine         = "postgres"
  engine_version = var.db_engine_version
  instance_class = var.db_instance_class

  db_name  = var.db_name
  username = var.db_username
  password = random_password.db.result

  allocated_storage     = var.db_allocated_storage
  max_allocated_storage = var.db_allocated_storage * 5
  storage_type          = "gp3"
  storage_encrypted     = true

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [var.rds_security_group_id]
  publicly_accessible    = false
  multi_az               = var.db_multi_az

  backup_retention_period    = 7
  backup_window              = "07:00-08:00"
  maintenance_window         = "Mon:08:30-Mon:09:30"
  auto_minor_version_upgrade = true

  deletion_protection       = var.deletion_protection
  skip_final_snapshot       = false
  final_snapshot_identifier = "${var.name}-final-${formatdate("YYYYMMDDhhmm", timestamp())}"

  enabled_cloudwatch_logs_exports = ["postgresql"]

  tags = merge(var.tags, { Name = var.name })

  lifecycle {
    # The password lives in Secrets Manager after creation; rotating it there
    # should not force a replacement plan here.
    # final_snapshot_identifier carries a creation timestamp so a rebuilt
    # instance never collides with the snapshot an earlier destroy left behind.
    ignore_changes = [password, final_snapshot_identifier]
  }
}

resource "aws_elasticache_subnet_group" "main" {
  name       = var.name
  subnet_ids = var.private_subnet_ids

  tags = merge(var.tags, { Name = var.name })
}

# Single node: Celery's broker and the rate-limit counters are both rebuildable,
# so a replica is not worth the cost until traffic justifies it.
resource "aws_elasticache_replication_group" "main" {
  replication_group_id = var.name
  description          = "Celery broker and rate-limit counters for ${var.name}"

  engine                     = "redis"
  engine_version             = var.redis_engine_version
  node_type                  = var.redis_node_type
  num_cache_clusters         = 1
  port                       = 6379
  parameter_group_name       = "default.redis7"
  auto_minor_version_upgrade = true

  subnet_group_name  = aws_elasticache_subnet_group.main.name
  security_group_ids = [var.redis_security_group_id]

  at_rest_encryption_enabled = true
  transit_encryption_enabled = var.redis_transit_encryption_enabled

  snapshot_retention_limit = 1
  maintenance_window       = "mon:09:30-mon:10:30"

  tags = merge(var.tags, { Name = var.name })
}
