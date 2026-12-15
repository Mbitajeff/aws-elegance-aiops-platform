output "state_bucket" {
  description = "S3 bucket that holds the state of every stack."
  value       = aws_s3_bucket.state.bucket
}

output "ecr_repositories" {
  description = "Image repository URL per service."
  value       = { for k, r in aws_ecr_repository.service : k => r.repository_url }
}

output "alerts_topic_arn" {
  description = "SNS topic for budget and reminder emails."
  value       = aws_sns_topic.alerts.arn
}

output "github_ci_role_arn" {
  description = "Set this as the GitHub repository variable AWS_ROLE_ARN."
  value       = aws_iam_role.github_ci.arn
}
