"""API Gateway -> validate -> DynamoDB (PENDING) -> SQS.

Env vars: TABLE_NAME, QUEUE_URL
"""
import base64
import json
import logging
import os
import re
import uuid
from datetime import datetime, timezone
from decimal import Decimal

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
sqs = boto3.client("sqs")
QUEUE_URL = os.environ["QUEUE_URL"]

EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


def response(status, body):
    return {
        "statusCode": status,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body),
    }


def now():
    return datetime.now(timezone.utc).isoformat()


def validate(order):
    if not isinstance(order, dict):
        return ["Body must be a JSON object"]

    errors = []

    name = order.get("customerName")
    if not isinstance(name, str) or not 1 <= len(name.strip()) <= 100:
        errors.append("customerName is required (max 100 characters)")

    email = order.get("customerEmail")
    if not isinstance(email, str) or len(email) > 254 or not EMAIL_RE.match(email):
        errors.append("customerEmail must be a valid email")

    items = order.get("items")
    if not isinstance(items, list) or not 1 <= len(items) <= 50:
        return errors + ["items must be a list of 1 to 50 entries"]

    for i, item in enumerate(items):
        if not isinstance(item, dict):
            errors.append(f"items[{i}] must be an object")
            continue

        product = item.get("productId")
        if not isinstance(product, str) or not 1 <= len(product.strip()) <= 64:
            errors.append(f"items[{i}].productId is required")

        qty = item.get("quantity")
        if type(qty) is not int or not 1 <= qty <= 1000:
            errors.append(f"items[{i}].quantity must be an integer from 1 to 1000")

        price = item.get("price")
        if (
            type(price) not in (int, Decimal)
            or not 0 < price <= 1_000_000
            or Decimal(price).as_tuple().exponent < -2
        ):
            errors.append(f"items[{i}].price must be positive, max 2 decimals")

    return errors


def lambda_handler(event, context):
    try:
        raw = event.get("body") or ""
        if event.get("isBase64Encoded"):
            raw = base64.b64decode(raw).decode("utf-8")
        order = json.loads(raw, parse_float=Decimal)
    except ValueError:
        return response(400, {"message": "Invalid JSON body"})

    errors = validate(order)
    if errors:
        return response(400, {"message": "Validation failed", "errors": errors})

    order_id = str(uuid.uuid4())
    # Copy only the validated fields
    items = [
        {
            "productId": i["productId"].strip(),
            "quantity": i["quantity"],
            "price": Decimal(i["price"]),
        }
        for i in order["items"]
    ]
    total = sum(i["price"] * i["quantity"] for i in items)
    timestamp = now()

    table.put_item(
        Item={
            "orderId": order_id,
            "customerName": order["customerName"].strip(),
            "customerEmail": order["customerEmail"],
            "items": items,
            "totalAmount": total,
            "status": "PENDING",
            "createdAt": timestamp,
            "updatedAt": timestamp,
        },
        ConditionExpression="attribute_not_exists(orderId)",
    )

    try:
        sqs.send_message(
            QueueUrl=QUEUE_URL,
            MessageBody=json.dumps({"orderId": order_id}),
        )
    except Exception:
        logger.exception("Failed to queue order %s", order_id)
        table.update_item(
            Key={"orderId": order_id},
            UpdateExpression="SET #s = :s, updatedAt = :t",
            ExpressionAttributeNames={"#s": "status"},
            ExpressionAttributeValues={":s": "QUEUE_FAILED", ":t": now()},
        )
        return response(500, {"message": "Could not queue order, please retry"})

    logger.info("Order %s queued", order_id)
    return response(202, {"orderId": order_id, "status": "PENDING"})
