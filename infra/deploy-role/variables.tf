variable "region" {
  type    = string
  default = "eu-west-2"
}

variable "repo_id" {
  type        = string
  description = "Github repository ID"
}

variable "bucket_name" {
  type    = string 
  default = "daily-challenge-frontend-f69a1f06"
}
