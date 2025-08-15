resource "aws_ecr_repository" "genai_repo" {
  name = "${var.project_name}-repo"
  image_scanning_configuration {
    scan_on_push = true
  }
  tags = {
    Project = var.project_name
    Env     = var.env
  }
}

resource "aws_iam_role" "ecr_pull_role" {
  name = "${var.project_name}-ecr-pull-role"
  assume_role_policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Principal = {
        Service = "ec2.amazonaws.com"
      }
      Action = "sts:AssumeRole"
    }]
  })
  tags = {
    Project = var.project_name
    Env     = var.env
  }
}

resource "aws_iam_role_policy" "ecr_pull_policy" {
  name = "${var.project_name}-ecr-pull-policy"
  role = aws_iam_role.ecr_pull_role.id
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{
      Effect = "Allow"
      Action = [
        "ecr:GetDownloadUrlForLayer",
        "ecr:BatchGetImage",
        "ecr:BatchCheckLayerAvailability",
        "ecr:GetAuthorizationToken"
      ]
      Resource = "*"
    }]
  })
}
