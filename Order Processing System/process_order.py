"""SQS -> process order -> SNS confirmation -> DynamoDB (CONFIRMED).

Env vars: TABLE_NAME, TOPIC_ARN, MAX_RECEIVE_COUNT (match the queue's redrive policy)
"""
import json
import logging
import os
from datetime import datetime, timezone

import boto3

logger = logging.getLogger()
logger.setLevel(logging.INFO)

table = boto3.resource("dynamodb").Table(os.environ["TABLE_NAME"])
sns = boto3.client("sns")
TOPIC_ARN = os.environ["TOPIC_ARN"]
MAX_RECEIVE_COUNT = int(os.environ.get("MAX_RECEIVE_COUNT", "3"))


def set_status(order_id, status):
    table.update_item(
        Key={"orderId": order_id},
        UpdateExpression="SET #s = :s, updatedAt = :t",
        ConditionExpression="attribute_exists(orderId)",
        ExpressionAttributeNames={"#s": "status"},
        ExpressionAttributeValues={
            ":s": status,
            ":t": datetime.now(timezone.utc).isoformat(),
        },
    )


def process(order_id):
    order = table.get_item(Key={"orderId": order_id}, ConsistentRead=True).get("Item")
    if not order:
        raise ValueError(f"Order {order_id} not found")

    # SQS delivers at least once, so skip finished orders
    if order["status"] == "CONFIRMED":
        logger.info("Order %s already confirmed, skipping", order_id)
        return

    set_status(order_id, "PROCESSING")

    # Business logic (payment, inventory, etc.) goes here

    sns.publish(
        TopicArn=TOPIC_ARN,
        Subject="Order Confirmation",
        Message=(
            f"Hello {order['customerName']},\n\n"
            f"Your order {order_id} is confirmed.\n"
            f"Total: {order['totalAmount']:.2f}"
        ),
    )

    set_status(order_id, "CONFIRMED")
    logger.info("Order %s confirmed", order_id)


def lambda_handler(event, context):
    failures = []

    for record in event["Records"]:
        order_id = None
        try:
            order_id = json.loads(record["body"])["orderId"]
            process(order_id)
        except Exception:
            logger.exception("Failed message %s", record["messageId"])
            failures.append({"itemIdentifier": record["messageId"]})

            # Last attempt: SQS moves the message to the DLQ after this
            attempts = int(record["attributes"]["ApproximateReceiveCount"])
            if order_id and attempts >= MAX_RECEIVE_COUNT:
                try:
                    set_status(order_id, "FAILED")
                except Exception:
                    logger.exception("Could not mark order %s FAILED", order_id)

    # Only the failed messages are retried
    return {"batchItemFailures": failures}
