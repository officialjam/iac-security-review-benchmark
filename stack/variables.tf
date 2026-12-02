variable "region" {
  type    = string
  default = "eu-central-1"
}

variable "env" {
  type    = string
  default = "prod"
}

variable "vpc_cidr" {
  type    = string
  default = "10.20.0.0/16"
}

variable "api_image" {
  type        = string
  description = "Container image for the orders API"
  default     = "public.ecr.aws/example/orders-api:1.4.2"
}

variable "admin_cidr" {
  type        = string
  description = "Office VPN range allowed to reach the bastion"
  default     = "203.0.113.0/24"
}
