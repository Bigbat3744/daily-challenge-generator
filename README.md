# 🧠 Daily Coding Challenge Generator — Serverless DevOps Project

[![AWS](https://img.shields.io/badge/AWS-Serverless-orange?logo=amazon-aws)](https://aws.amazon.com)
[![Terraform](https://img.shields.io/badge/IaC-Terraform-purple?logo=terraform)](https://www.terraform.io)
[![Python](https://img.shields.io/badge/Python-Lambda-blue?logo=python)](https://www.python.org)
[![Live Demo](https://img.shields.io/badge/Live-Demo-success)](http://daily-challenge-frontend-f69a1f06.s3-website.eu-west-2.amazonaws.com)

> **Serverless coding challenge platform with automated daily delivery**

**[Live Demo](http://daily-challenge-frontend-f69a1f06.s3-website.eu-west-2.amazonaws.com)** | **[API](https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge)** | **[Journey](#-the-journey-challenges-faced--lessons-learned)**
## Overview
 
This project is a fully serverless application built on AWS using **Lambda**, **API Gateway**, **DynamoDB**, and **S3**, provisioned entirely with **Terraform**. It delivers daily coding challenges via a public API and tracks completed challenges, with a frontend hosted on S3.

But more than just infrastructure, this project is a story of persistence, troubleshooting, and growth—each error faced and resolved became a lesson in cloud engineering.

---

## 🌍 Live Demo

- **Challenge API Endpoint:** [`/challenge`](https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge)
- **Frontend Website:** [`daily-challenge-frontend`](http://daily-challenge-frontend-f69a1f06.s3-website.eu-west-2.amazonaws.com)

---

## 🧱 Architecture

````
┌──────────────────────────────────────────────────────────┐
│                    User's Browser                         │
└─────────────────────┬────────────────────────────────────┘
                      │
          ┌───────────┴───────────┐
          │                       │
          ▼                       ▼
┌─────────────────┐    ┌─────────────────────┐
│  S3 Frontend    │    │   API Gateway       │
│  - Static HTML  │    │   - REST endpoint   │
│  - JavaScript   │    │   - /prod/challenge │
└─────────────────┘    └──────────┬──────────┘
                                  │
                                  ▼
                       ┌─────────────────────┐
                       │   Lambda Function   │
                       │   - Generate random │
                       │     challenge       │
                       │   - Python 3.9      │
                       └──────────┬──────────┘
                                  │
                       ┌──────────┴──────────┐
                       │                     │
                       ▼                     ▼
            ┌─────────────────┐   ┌─────────────────┐
            │   DynamoDB      │   │  CloudWatch     │
            │   - Completed   │   │  - Logs         │
            │     challenges  │   │  - Monitoring   │
            └─────────────────┘   └─────────────────┘

                All provisioned with Terraform


| Component              | Purpose                                                                 |
|------------------------|-------------------------------------------------------------------------|
| `AWS Lambda`           | Generates coding challenges dynamically                                 |
| `API Gateway`          | Serves challenges via RESTful endpoint                                  |
| `DynamoDB`             | Stores completed challenges for tracking                                |
| `S3 Static Website`    | Frontend interface for users                                            |
| `Terraform`            | Infrastructure as Code for reproducibility and automation              |

---

## 🛠️ Technologies Used

- **Terraform** for IaC
- **AWS Lambda** (Python)
- **API Gateway**
- **DynamoDB**
- **S3**
- **IAM Roles & Policies**
- **GitHub Actions** (planned for CI/CD)

## 📡 API Reference

### `GET /prod/challenge`

Returns a random coding challenge.

**Request:**
````bash
curl https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge
````

**Response:**
````json
{
  "id": "uuid-here",
  "title": "Two Sum",
  "difficulty": "Easy",
  "description": "Given an array of integers...",
  "examples": [...],
  "hints": [...]
}
````

**Status Codes:**
- `200` - Success
- `500` - Internal server error

## 🚀 Deployment Guide

### Prerequisites
- AWS Account with CLI configured
- Terraform >= 1.0
- Python 3.9+

### Deploy Infrastructure

````bash
# Clone repository
git clone https://github.com/Bigbat3744/daily-challenge-generator
cd daily-challenge-generator

# Deploy with Terraform
cd terraform
terraform init
terraform plan
terraform apply

# Terraform will output:
# - API Gateway URL
# - S3 Website URL
# - Lambda Function ARN
````

### Test Deployment

````bash
# Get API URL from Terraform output
API_URL=$(terraform output -raw api_gateway_url)

# Test endpoint
curl $API_URL/prod/challenge

# Should return a coding challenge JSON
````

## 💰 Cost Analysis

**Monthly Operating Cost:** ~$0.50

| Service | Usage | Cost |
|---------|-------|------|
| Lambda | 1000 requests/month, 128MB memory | $0.00 (1M free) |
| API Gateway | 1000 requests/month | $0.00 (1M free 12 months) |
| DynamoDB | On-demand, <1GB | $0.00 (25 GB free) |
| S3 | Static hosting, <1GB | $0.50 (5 GB free, then $0.023/GB) |
| CloudWatch Logs | 5 GB/month | $0.00 (5 GB free) |

**Total:** $0-1/month within free tier limits

### 5. **Frontend-Backend Integration**

**Problem:**  
Frontend wasn't displaying challenges from the API. CORS errors in browser console.

**Resolution:**
- Added CORS configuration to API Gateway
- Updated Lambda response to include CORS headers:
````python
return {
    'statusCode': 200,
    'headers': {
        'Access-Control-Allow-Origin': '*',
        'Content-Type': 'application/json'
    },
    'body': json.dumps(challenge)
}
````

**Lesson:**  
Serverless applications require explicit CORS configuration at multiple layers (API Gateway + Lambda response headers).

---

### 6. **Terraform State Management**

**Problem:**  
Lost Terraform state after laptop refresh, couldn't update infrastructure.

**Resolution:**  
Migrated to S3 backend for state storage:
````hcl
terraform {
  backend "s3" {
    bucket = "my-terraform-state"
    key    = "daily-challenge/terraform.tfstate"
    region = "eu-west-2"
  }
}
````

**Lesson:**  
Always use remote state backends in production. Local state files are fragile.
---

## 📖 The Journey: Challenges Faced & Lessons Learned

### 1. **Terraform IAM Role Creation — Access Denied (403)**

**Problem:**  
Terraform failed to create the IAM role for Lambda due to insufficient permissions:

**Resolution:**  
I updated the IAM user (`github-actions-s3-user`) to include:
- `IAMFullAccess`
- `AWSLambda_FullAccess`
- `AmazonAPIGatewayAdministrator`

**Lesson:**  
Understanding AWS IAM policies is critical. Permissions must be explicitly granted for Terraform to manage resources.

---

### 2. **API Gateway Deployment — Access Denied**

**Problem:**  
Terraform couldn’t create the API Gateway due to missing `apigateway:POST` permissions.

**Resolution:**  
Added `AmazonAPIGatewayAdministrator` to the IAM user. Re-ran `terraform apply` successfully.

**Lesson:**  
Even seemingly minor permissions like `POST` can block entire workflows. Always verify IAM policies before deploying.

---

### 3. **Lambda Packaging & Deployment**

**Problem:**  
Packaging the Lambda function correctly and wiring it to API Gateway required careful attention to:
- Handler format
- IAM execution role
- Lambda permissions for API Gateway invocation

**Resolution:**  
Defined `aws_lambda_permission` and `aws_api_gateway_integration` resources in Terraform. Verified the handler and runtime configuration.

**Lesson:**  
Lambda + API Gateway integration is powerful but unforgiving—every detail matters.

---

### 4. **Testing the Endpoint**

**Problem:**  
After deployment, I needed to verify the API was returning valid challenge data.

**Resolution:**  
Used `curl` to test the endpoint:
```bash
curl https://rayofvvjz4.execute-api.eu-west-2.amazonaws.com/prod/challenge

