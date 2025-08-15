variable "project_name" {
  description = "Project name prefix for resources"
  type        = string
}

variable "env" {
  description = "Environment (e.g., dev, prod)"
  type        = string
  default     = "dev"
}

variable "aws_region" {
  description = "AWS region to create resources in"
  type        = string
}
