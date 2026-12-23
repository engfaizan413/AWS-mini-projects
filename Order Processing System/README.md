# Order Processing System

A serverless order processing application on AWS, built using the AWS Console (`us-east-1`).

## How it works

1. API Gateway receives the order.
2. `create_order` Lambda validates it, saves it to DynamoDB as `PENDING` and sends the order ID to SQS.
3. `process_order` Lambda reads the message and processes the order.
4. SNS sends a confirmation email and the status becomes `CONFIRMED`.
5. Messages that fail 3 times move to the Dead Letter Queue.

```mermaid
flowchart LR
    C[Client] --> A[API Gateway] --> L1[Lambda: create_order]
    L1 --> D[(DynamoDB)]
    L1 --> Q[SQS: order-queue]
    Q --> L2[Lambda: process_order]
    L2 --> D
    L2 --> S[SNS] --> E[Email]
    Q -->|after 3 failures| DLQ[SQS: order-dlq]
```

## Setup

1. **DynamoDB:** create table `Orders` with partition key `orderId` (String).
2. **SQS:** create `order-dlq`, then `order-queue`. On `order-queue`, set the DLQ to `order-dlq`, maximum receives 3 and visibility timeout 60s.
3. **SNS:** create topic `order-confirmations`, add an email subscription and confirm it.
4. **Lambda:** create `create_order` and `process_order` with a Python runtime, paste the code and deploy.
5. **Environment variables:**

| Function | Variables |
|---|---|
| `create_order` | `TABLE_NAME`, `QUEUE_URL` |
| `process_order` | `TABLE_NAME`, `TOPIC_ARN`, `MAX_RECEIVE_COUNT=3` |

6. **IAM:** add an inline policy to each function's role.

| Function | Permissions |
|---|---|
| `create_order` | `dynamodb:PutItem`, `dynamodb:UpdateItem`, `sqs:SendMessage` |
| `process_order` | `dynamodb:GetItem`, `dynamodb:UpdateItem`, `sqs:ReceiveMessage`, `sqs:DeleteMessage`, `sqs:GetQueueAttributes`, `sns:Publish` |

7. **Trigger:** add `order-queue` to `process_order` and enable **Report batch item failures**.
8. **API Gateway:** create an HTTP API with route `POST /orders` integrated with `create_order`.


### API Gateway Route
![API Gateway Route](./screenshots/01-API-Gateway-route.png)

### Order Validation Lambda
![Order Validation Lambda](./screenshots/02-order-validation-lambda.png)

### Process Lambda
![Process Lambda](./screenshots/03-process-lambda.png)

### SQS Queues
![SQS Queues](./screenshots/04-sqs-queues.png)

### DynamoDB Table
![DynamoDB Table](./screenshots/05-dynamodb-table.png)

### DynamoDB Orders
![DynamoDB Orders](./screenshots/06-dynamodb-orders.png)

### SNS Email
![SNS Email](./screenshots/07-sns-email.png)

### SNS Email Confirmed
![SNS Email Confirmed](./screenshots/08-sns-ecmail-confirmed.png)

### Order Confirmation
![Order Confirmation](./screenshots/09-order-confirmation.png)

### CloudWatch Logs
![CloudWatch Logs](./screenshots/10-cloudWatch-logs.png)

## Testing

Send a `POST` request from Postman to `https://<api-id>.execute-api.us-east-1.amazonaws.com/orders`:

```json
{
  "customerName": "Faizan Afzal",
  "customerEmail": "engrfaizan0@gmail.com",
  "items": [{ "productId": "SKU-1", "quantity": 2, "price": 499.50 }]
}
```

Expected: `202 Accepted`, status `CONFIRMED` in DynamoDB and a confirmation email.

## Issues faced and fixes

| Issue | Cause | Fix |
|---|---|---|
| `Not Found` | No valid API route | Created `POST /orders` |
| `KeyError: 'TABLE_NAME'` | Missing environment variable | Added the variables |
| `AccessDeniedException` | Missing IAM permissions | Added inline policies |
| `Invalid parameter: TopicArn` | Wrong topic ARN | Used the ARN from SNS |

## Author

Faizan Afzal
