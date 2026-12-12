variable "region" {
  description = "AWS region to deploy resources"
  default     = "eu-west-2"
}
variable "bucket_name" {
  description = "Name of the S3 bucket for frontend hosting"
  type        = string
}


