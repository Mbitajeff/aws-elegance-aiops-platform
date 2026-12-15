output "storefront_url" {
  description = "The shop, served through CloudFront."
  value       = "https://${aws_cloudfront_distribution.storefront.domain_name}"
}

output "distribution_id" {
  description = "CloudFront distribution id (for cache invalidations)."
  value       = aws_cloudfront_distribution.storefront.id
}

output "web_acl_arn" {
  description = "WAF web ACL in front of the storefront."
  value       = aws_wafv2_web_acl.storefront.arn
}
