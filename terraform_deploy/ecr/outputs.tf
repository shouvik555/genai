output "ecr_repository_url" {
  description = "ECR Repository URL"
  value       = aws_ecr_repository.genai_repo.repository_url
}

output "ecr_repository_name" {
  description = "ECR Repository Name"
  value       = aws_ecr_repository.genai_repo.name
}

output "ecr_pull_role_arn" {
  description = "IAM Role ARN for pulling from ECR"
  value       = aws_iam_role.ecr_pull_role.arn
}

