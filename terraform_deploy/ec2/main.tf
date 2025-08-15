data "aws_ami" "amazon_linux" {
  most_recent = true
  owners      = ["amazon"]

  filter {
    name   = "name"
    values = ["al2023-ami-*-x86_64"]
  }
}

resource "aws_instance" "genai_ec2" {
  ami                    = data.aws_ami.amazon_linux.id
  instance_type          = "t3.micro"
  key_name               = var.key_pair_name
  vpc_security_group_ids = [aws_security_group.genai_sg.id]

  user_data = <<-EOF
              #!/bin/bash
              set -e

              # Install dependencies
              dnf update -y
              dnf install -y docker nginx certbot python3-certbot-nginx git python3-pip

              systemctl enable --now docker
              systemctl enable --now nginx
              usermod -aG docker ec2-user

              # Create app dir
              mkdir -p /opt/genai/vector_store
              chown -R ec2-user:ec2-user /opt/genai

              # Pull latest Docker image (replace with your ECR or Docker Hub)
              docker pull your-dockerhub-user/genai:latest

              # Run uploader
              docker run -d --name uploader --restart unless-stopped \
                -p 8502:8502 \
                -v /opt/genai/vector_store:/app/vector_store \
                -e OPENAI_API_KEY="${var.openai_api_key}" \
                -e HUGGINGFACEHUB_API_TOKEN="${var.huggingface_api_key}" \
                your-dockerhub-user/genai:latest \
                streamlit run uploader.py --server.address=0.0.0.0 --server.port=8502 --server.enableCORS=false --server.enableXsrfProtection=false

              # Run chatbot
              docker run -d --name chatbot --restart unless-stopped \
                -p 8501:8501 \
                -v /opt/genai/vector_store:/app/vector_store \
                -e OPENAI_API_KEY="${var.openai_api_key}" \
                -e HUGGINGFACEHUB_API_TOKEN="${var.huggingface_api_key}" \
                your-dockerhub-user/genai:latest \
                streamlit run chatbot.py --server.address=0.0.0.0 --server.port=8501 --server.enableCORS=false --server.enableXsrfProtection=false

              # Nginx reverse proxy config
              cat <<EOC > /etc/nginx/conf.d/genai.conf
              server {
                  listen 80;
                  server_name ${var.upload_subdomain}.${var.domain_name};
                  client_max_body_size 64m;
                  location / {
                      proxy_pass http://127.0.0.1:8502;
                      proxy_set_header Host \$host;
                      proxy_set_header X-Real-IP \$remote_addr;
                      proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
                      proxy_set_header X-Forwarded-Proto \$scheme;
                  }
              }

              server {
                  listen 80;
                  server_name ${var.chatbot_subdomain}.${var.domain_name};
                  client_max_body_size 32m;
                  location / {
                      proxy_pass http://127.0.0.1:8501;
                      proxy_set_header Host \$host;
                      proxy_set_header X-Real-IP \$remote_addr;
                      proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
                      proxy_set_header X-Forwarded-Proto \$scheme;
                  }
              }
              EOC

              systemctl reload nginx

              # Certbot HTTPS
              certbot --nginx -d ${var.upload_subdomain}.${var.domain_name} -d ${var.chatbot_subdomain}.${var.domain_name} --non-interactive --agree-tos -m admin@${var.domain_name} --redirect
              EOF

  tags = {
    Name = "${var.project_name}-instance"
  }
}

resource "aws_eip" "genai_eip" {
  instance = aws_instance.genai_ec2.id
}

output "ec2_public_ip" {
  value = aws_eip.genai_eip.public_ip
}
