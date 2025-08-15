variable "aws_region" {
  description = "AWS region"
  type        = string
}

variable "key_pair_name" {
  description = "Existing EC2 key pair for SSH"
}

variable "project_name" {
  description = "Project name prefix for AWS resources"
  type        = string
}

variable "domain_name" {
  description = "Base domain (e.g., yourdomain.com)"
}

variable "upload_subdomain" {
  default = "upload"
}

variable "chatbot_subdomain" {
  default = "genai"
}

variable "openai_api_key" {
  description = "Your OpenAI API key"
  sensitive   = true
}

variable "huggingface_api_key" {
  description = "Your HuggingFace API key"
  sensitive   = true
}
