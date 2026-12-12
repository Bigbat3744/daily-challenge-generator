import json
import logging
import os 
import random

logger = logging.getLogger()
logger.setLevel(logging.INFO)

ALLOWED_ORIGIN = os.environ.get("ALLOWED_ORIGIN", "")

CHALLENGES = [
    "Build a REST API with Flask",
    "Write a Terraform module for EC2",
    "Automate S3 uploads with Boto3",
    "Create a CI/CD pipeline with GitHub Actions",
    "Secure an API Gateway with IAM roles",
]



def lambda_handler(event, context):
    selected = random.choice(CHALLENGES)
    logger.info(json.dumps({
        "event": "challenge_served",
        "challenge": selected,
        "request_id": context.aws_request_id,
    }))
    return {
        "statusCode": 200,
        "headers": {
            "Content-Type": "application/json",
            "Access-Control-Allow-Origin": ALLOWED_ORIGIN,
        },
        "body": json.dumps({"challenge": selected}),
    }
