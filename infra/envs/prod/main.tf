module "network" {
  source = "../../modules/network"

  name               = var.name
  enable_nat_gateway = var.enable_nat_gateway

  tags = local.common_tags
}

module "data" {
  source = "../../modules/data"

  deletion_protection = var.db_deletion_protection

  name                    = var.name
  private_subnet_ids      = module.network.private_subnet_ids
  rds_security_group_id   = module.network.rds_security_group_id
  redis_security_group_id = module.network.redis_security_group_id

  db_instance_class = var.db_instance_class
  db_multi_az       = var.db_multi_az
  redis_node_type   = var.redis_node_type

  tags = local.common_tags
}

module "edge" {
  source = "../../modules/edge"

  name               = var.name
  domain_name        = var.domain_name
  vpc_id             = module.network.vpc_id
  public_subnet_ids  = module.network.public_subnet_ids
  security_group_ids = [module.network.alb_security_group_id]

  tags = local.common_tags
}

module "ci" {
  source = "../../modules/ci"

  name                       = var.name
  github_repository          = var.github_repository
  github_repository_id       = var.github_repository_id
  github_repository_owner_id = var.github_repository_owner_id

  tags = local.common_tags
}
