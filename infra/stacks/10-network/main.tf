# Network for Elegance in Cape Town: three Availability Zones, private
# subnets for pods, public subnets only for load balancers, isolated
# subnets for the EKS control plane and the database.

data "aws_availability_zones" "available" {
  # af-south-1 also lists the Lagos Local Zone (af-south-1-los-1a), and will
  # list Nairobi (af-south-1-nbo-1a) when it opens. Keep only the three real
  # Availability Zones here; Local Zones are added on purpose, never by accident.
  filter {
    name   = "opt-in-status"
    values = ["opt-in-not-required"]
  }
}

locals {
  azs = slice(data.aws_availability_zones.available.names, 0, 3)

  tags = {
    Project     = var.project
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Stack       = "10-network"
  }
}

module "vpc" {
  source  = "terraform-aws-modules/vpc/aws"
  version = "6.9.0"

  name = var.project
  cidr = var.vpc_cidr
  azs  = local.azs

  # 10.40.0.0/19, 10.40.32.0/19, 10.40.64.0/19: room for many pods per zone.
  private_subnets = [for i, az in local.azs : cidrsubnet(var.vpc_cidr, 3, i)]
  # 10.40.96.0/24 ...: load balancers only.
  public_subnets = [for i, az in local.azs : cidrsubnet(var.vpc_cidr, 8, i + 96)]
  # 10.40.100.0/24 ...: EKS control plane network interfaces.
  intra_subnets = [for i, az in local.azs : cidrsubnet(var.vpc_cidr, 8, i + 100)]
  # 10.40.104.0/24 ...: RDS, no route to the internet.
  database_subnets             = [for i, az in local.azs : cidrsubnet(var.vpc_cidr, 8, i + 104)]
  create_database_subnet_group = true

  # One NAT gateway instead of three: a zone outage would cut outbound
  # internet for the other zones, which is acceptable for a demo and saves
  # two NAT gateways' hourly charge. Set one_nat_gateway_per_az for production.
  enable_nat_gateway = true
  single_nat_gateway = true

  enable_dns_hostnames = true
  enable_dns_support   = true

  # The default security group allows nothing.
  manage_default_security_group = true

  # Flow logs to CloudWatch, for investigations and audit evidence.
  enable_flow_log                                 = true
  create_flow_log_cloudwatch_log_group            = true
  create_flow_log_cloudwatch_iam_role             = true
  flow_log_max_aggregation_interval               = 60
  flow_log_cloudwatch_log_group_retention_in_days = var.flow_log_retention_days

  public_subnet_tags = {
    "kubernetes.io/role/elb" = 1
  }

  private_subnet_tags = {
    "kubernetes.io/role/internal-elb" = 1
    # Karpenter launches nodes into subnets carrying this tag.
    "karpenter.sh/discovery" = var.project
  }
}

# Free gateway endpoint: image layers from ECR and other S3 traffic stay on
# the AWS network instead of going through (and being billed by) the NAT gateway.
resource "aws_vpc_endpoint" "s3" {
  vpc_id            = module.vpc.vpc_id
  service_name      = "com.amazonaws.${var.region}.s3"
  vpc_endpoint_type = "Gateway"
  route_table_ids   = module.vpc.private_route_table_ids

  tags = {
    Name = "${var.project}-s3"
  }
}
