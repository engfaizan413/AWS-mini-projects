import json
import uuid
import boto3
from botocore.exceptions import ClientError

table = boto3.resource("dynamodb").Table("Tasks")

def reply(code, body):
    return {
        "statusCode": code,
        "headers": {"Content-Type": "application/json"},
        "body": json.dumps(body)
    }

def lambda_handler(event, context):
    print("EVENT:", json.dumps(event))

    # Payload 2.0 sends routeKey; 1.0 sends httpMethod and resource
    route = event.get("routeKey") or f"{event.get('httpMethod')} {event.get('resource')}"
    task_id = (event.get("pathParameters") or {}).get("id")
    print("ROUTE:", route, "ID:", task_id)

    try:
        data = json.loads(event.get("body") or "{}")
    except json.JSONDecodeError:
        return reply(400, {"error": "Invalid JSON"})
    if not isinstance(data, dict):
        return reply(400, {"error": "Body must be a JSON object"})

    title = data.get("title")
    status = data.get("status", "pending")

    try:
        if route == "POST /tasks":
            if not title:
                return reply(400, {"error": "title is required"})
            item = {"id": str(uuid.uuid4())[:8], "title": title, "status": status}
            table.put_item(Item=item)
            return reply(201, item)

        if route == "GET /tasks":
            return reply(200, table.scan()["Items"])

        if route == "GET /tasks/{id}":
            item = table.get_item(Key={"id": task_id}).get("Item")
            return reply(200, item) if item else reply(404, {"error": "Not found"})

        if route == "PUT /tasks/{id}":
            if not title:
                return reply(400, {"error": "title is required"})
            result = table.update_item(
                Key={"id": task_id},
                UpdateExpression="SET title = :t, #s = :s",
                ExpressionAttributeNames={"#s": "status"},
                ExpressionAttributeValues={":t": title, ":s": status},
                ConditionExpression="attribute_exists(id)",
                ReturnValues="ALL_NEW"
            )
            return reply(200, result["Attributes"])

        if route == "DELETE /tasks/{id}":
            table.delete_item(
                Key={"id": task_id},
                ConditionExpression="attribute_exists(id)"
            )
            return reply(200, {"deleted": task_id})

        return reply(404, {"error": "Unknown route", "route": route})

    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            return reply(404, {"error": "Not found"})
        raise