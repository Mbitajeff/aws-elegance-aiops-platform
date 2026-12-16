# The shop's front door: CloudFront serves shoppers from the Nairobi edge,
# WAF filters bad traffic there, and only CloudFront can reach the ALB in
# N. Virginia (security group from 40-platform).
#
# Apply after Argo CD has created the storefront Ingress (its ALB is looked
# up by the tags the AWS Load Balancer Controller gives it): `make edge`.

data "aws_lb" "storefront" {
  tags = {
    "elbv2.k8s.aws/cluster" = var.project
    "ingress.k8s.aws/stack" = "${var.project}/web"
  }
}

data "aws_cloudfront_cache_policy" "disabled" {
  name = "Managed-CachingDisabled"
}

data "aws_cloudfront_cache_policy" "optimized" {
  name = "Managed-CachingOptimized"
}

# Forwards cookies, query strings and every header including Host, so
# Next.js server actions see the same origin the browser used.
data "aws_cloudfront_origin_request_policy" "all_viewer" {
  name = "Managed-AllViewer"
}

data "aws_cloudfront_response_headers_policy" "security" {
  name = "Managed-SecurityHeadersPolicy"
}

locals {
  tags = {
    Project     = var.project
    Environment = var.environment
    Owner       = var.owner
    ManagedBy   = "terraform"
    Stack       = "50-edge"
  }
}

# ---------------------------------------------------------------------------
# WAF
# ---------------------------------------------------------------------------

resource "aws_wafv2_web_acl" "storefront" {
  provider = aws.virginia

  name        = "${var.project}-storefront"
  description = "Elegance storefront: AWS managed rules plus a per-IP rate limit"
  scope       = "CLOUDFRONT"

  default_action {
    allow {}
  }

  rule {
    name     = "ip-reputation"
    priority = 0

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesAmazonIpReputationList"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "ip-reputation"
      sampled_requests_enabled   = true
    }
  }

  rule {
    name     = "common"
    priority = 1

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesCommonRuleSet"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "common"
      sampled_requests_enabled   = true
    }
  }

  rule {
    name     = "known-bad-inputs"
    priority = 2

    override_action {
      none {}
    }

    statement {
      managed_rule_group_statement {
        vendor_name = "AWS"
        name        = "AWSManagedRulesKnownBadInputsRuleSet"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "known-bad-inputs"
      sampled_requests_enabled   = true
    }
  }

  rule {
    name     = "rate-limit-per-ip"
    priority = 3

    action {
      block {}
    }

    statement {
      rate_based_statement {
        limit              = var.rate_limit_per_5_min
        aggregate_key_type = "IP"
      }
    }

    visibility_config {
      cloudwatch_metrics_enabled = true
      metric_name                = "rate-limit-per-ip"
      sampled_requests_enabled   = true
    }
  }

  visibility_config {
    cloudwatch_metrics_enabled = true
    metric_name                = "${var.project}-storefront"
    sampled_requests_enabled   = true
  }
}

# ---------------------------------------------------------------------------
# CloudFront
# ---------------------------------------------------------------------------

resource "aws_cloudfront_distribution" "storefront" {
  enabled         = true
  comment         = "Elegance storefront (origin: ALB in ${var.region})"
  price_class     = var.price_class
  http_version    = "http2and3"
  is_ipv6_enabled = true
  web_acl_id      = aws_wafv2_web_acl.storefront.arn

  origin {
    origin_id   = "storefront-alb"
    domain_name = data.aws_lb.storefront.dns_name

    # HTTP to the ALB: without a custom domain there is no certificate for the
    # ALB to present. Only CloudFront can reach it (security group). With a
    # domain, add an ACM certificate and switch this to https-only.
    custom_origin_config {
      http_port              = 80
      https_port             = 443
      origin_protocol_policy = "http-only"
      origin_ssl_protocols   = ["TLSv1.2"]
    }
  }

  # Pages, bag and checkout: always fresh, never cached (they carry cookies).
  default_cache_behavior {
    target_origin_id           = "storefront-alb"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD", "OPTIONS", "PUT", "POST", "PATCH", "DELETE"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = data.aws_cloudfront_cache_policy.disabled.id
    origin_request_policy_id   = data.aws_cloudfront_origin_request_policy.all_viewer.id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.security.id
  }

  # Fingerprinted JavaScript, CSS and fonts: cached at the Nairobi edge, so
  # repeat visits on slow mobile data skip the trip to N. Virginia.
  ordered_cache_behavior {
    path_pattern               = "/_next/static/*"
    target_origin_id           = "storefront-alb"
    viewer_protocol_policy     = "redirect-to-https"
    allowed_methods            = ["GET", "HEAD"]
    cached_methods             = ["GET", "HEAD"]
    compress                   = true
    cache_policy_id            = data.aws_cloudfront_cache_policy.optimized.id
    response_headers_policy_id = data.aws_cloudfront_response_headers_policy.security.id
  }

  restrictions {
    geo_restriction {
      restriction_type = "none"
    }
  }

  # The default *.cloudfront.net certificate. With a custom domain, use an
  # ACM certificate (us-east-1) and minimum_protocol_version = "TLSv1.2_2021".
  viewer_certificate {
    cloudfront_default_certificate = true
  }
}
