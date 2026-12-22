# Serverless Task Management API

A CRUD REST-style API for managing tasks, built on AWS serverless services in `us-east-1`.

## Architecture

```mermaid
flowchart LR
    C[Client / Postman] --> A[API Gateway<br/>HTTP API]
    A --> L[Lambda<br/>Task-api, Python]
    L --> D[(DynamoDB<br/>Tasks)]
    L --> W[CloudWatch Logs]
```

| Service | Purpose |
|---|---|
| API Gateway (HTTP API) | Routes requests, `$default` stage with auto-deploy |
| Lambda | Handles all five routes in one function |
| DynamoDB | `Tasks` table, partition key `id` (String) |
| IAM | Execution role and invoke permission |
| CloudWatch | Function logs |

## API

| Method | Path | Description | Success |
|---|---|---|---|
| POST | `/tasks` | Create a task | 201 |
| GET | `/tasks` | List tasks | 200 |
| GET | `/tasks/{id}` | Get one task | 200 |
| PUT | `/tasks/{id}` | Update a task (`title` required, `status` resets to `pending` if omitted) | 200 |
| DELETE | `/tasks/{id}` | Delete a task | 200 |

Errors: `400` for invalid input, `404` for an unknown task.

### Example

`POST /tasks`

```json
{"title": "Learn DynamoDB"}
```

Response (`201 Created`):

```json
{"id": "3c31bc79", "title": "Learn DynamoDB", "status": "pending"}
```

## Deployment (AWS Console)

1. **DynamoDB:** create table `Tasks` with partition key `id` (String).
2. **Lambda:** create function `Task-api` (Python), add `lambda_function.py`, click **Deploy**.
3. **IAM:** add the inline policy below to the function's execution role.
4. **API Gateway:** create an HTTP API, add a Lambda integration (payload format 2.0) and the five routes above.
5. **Test:** send requests to the Invoke URL with Postman.

```json
{
  "Version": "2012-10-17",
  "Statement": [{
    "Effect": "Allow",
    "Action": ["dynamodb:PutItem", "dynamodb:GetItem", "dynamodb:Scan",
               "dynamodb:UpdateItem", "dynamodb:DeleteItem"],
    "Resource": "arn:aws:dynamodb:us-east-1:ACCOUNT_ID:table/Tasks"
  }]
}
```

## ScreenShots

### DynamoDB Table

![DynamoDB Table](./screenshots/01-dynamodb-table.png)

### Lambda

![Lambda](./screenshots/02-Lambda.png)

### Execution Role

![Execution Role](./screenshots/03-Execution Role.png)

### API Gateway

![API Gateway](./screenshots/04-API-Gateway.png)

### CloudWatch Log Streams

![CloudWatch Log Streams](./screenshots/05-Cloud-Watch Log-Streams.png)

### CloudWatch Logs

![CloudWatch Logs](./screenshots/06-CloudWatch-Logs.png)

### Postman GET

![Postman GET](./screenshots/07-postman-GET.png)

### Postman DELETE

![Postman DELETE](./screenshots/08-postman-DELETE.png)

### Postman POST

![Postman POST](./screenshots/08-postman-POST.png)

## Troubleshooting Log

| Symptom | Root cause | Fix |
|---|---|---|
| `404 Not Found` | Request sent to `/` instead of `/tasks` | Corrected the URL |
| `404 Not Found` | Routes created as `/Tasks`; paths are case-sensitive | Recreated them as `/tasks` |
| `500`, `KeyError: 'routeKey'` | Lambda event had no `routeKey` (a payload 2.0 field) | Handler now reads both 1.0 and 2.0 formats |
| `500`, no new Lambda log | Invoke permission covered `/Tasks`, not `/tasks` | Recreated the API, which added correct permissions |

## Limitations and Next Steps

- [ ] Add authentication (the API is currently open)
- [ ] Add throttling
- [ ] Paginate `GET /tasks` (a single scan returns at most 1 MB)
- [ ] Rebuild the stack with Terraform

## Cleanup

Delete the HTTP API, Lambda function, DynamoDB table, IAM role and CloudWatch log group.
