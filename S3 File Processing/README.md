# Automated S3 File Processing Using AWS Lambda

## Project Overview

This project demonstrates an event-driven serverless architecture using Amazon S3, AWS Lambda, IAM, and Amazon CloudWatch.

Whenever a new object is uploaded to an Amazon S3 bucket, an S3 Event Notification automatically triggers an AWS Lambda function.

The Lambda function extracts the uploaded object's metadata, including:

- S3 bucket name
- File name
- File size (bytes)
- Upload timestamp

The extracted information is printed to CloudWatch Logs for monitoring and verification.

## Architecture

```mermaid
flowchart TD
    A[User / Local Machine] -->|Upload File| B[Amazon S3 Bucket]
    B -->|Object Created Event| C[S3 Event Notification]
    C -->|Invoke| D[AWS Lambda Function]
    D -->|Execution Logs| E[Amazon CloudWatch]
    F[IAM Execution Role] -.->|Permissions| D
    D -->|Uses| F
```

## AWS Services Used

| AWS Service | Purpose |

|---|---|
| Amazon S3 | Stores uploaded objects |
| AWS Lambda | Processes S3 event notifications |
| IAM | Provides permissions to Lambda |
| Amazon CloudWatch | Stores and monitors execution logs |

## Implementation

### 1. Amazon S3 Bucket

- Created an S3 bucket.
- Kept Block All Public Access enabled.
- Used the bucket as the source of uploaded files.
- Configured S3 Event Notifications.

### 2. AWS Lambda Function

Created a Lambda function using Python.

**Runtime:** Python 3.15

The function receives S3 event data and extracts object metadata.

### 3. IAM Execution Role

Configured an IAM execution role for the Lambda function.

Attached the AWS managed policy:

`AWSLambdaBasicExecutionRole`

This policy allows Lambda to:

- Create CloudWatch log groups.
- Create CloudWatch log streams.
- Write execution logs.

S3 invocation permission is configured separately through the Lambda resource-based policy.

### 4. S3 Event Notification

Configured an S3 Event Notification with the following settings:

| Configuration | Value |

|---|---|
| Event type | All object create events |
| Destination | AWS Lambda |
| Prefix | Not configured |
| Suffix | Not configured |

Whenever an object is created in the bucket, S3 sends an event notification to Lambda.

## Lambda Function Code

```python
import json
import urllib.parse

def lambda_handler(event, context):

    for record in event['Records']:

        bucket_name = record['s3']['bucket']['name']

        file_name = urllib.parse.unquote_plus(
            record['s3']['object']['key']
        )

        file_size = record['s3']['object']['size']

        upload_time = record['eventTime']

        print("New file uploaded to S3!")
        print(f"Bucket Name: {bucket_name}")
        print(f"File Name: {file_name}")
        print(f"File Size: {file_size} bytes")
        print(f"Upload Time: {upload_time}")

    return {
        'statusCode': 200,
        'body': json.dumps('S3 file processed successfully!')
    }
```

## How It Works

1. A user uploads an object to the S3 bucket.
2. S3 detects the object creation event.
3. S3 sends an event notification to Lambda.
4. Lambda receives the event payload.
5. The function extracts the bucket name, object key, object size, and event timestamp.
6. Lambda prints the extracted metadata.
7. CloudWatch captures the execution logs.

**Note:** The Lambda function reads object metadata from the event payload. It does not download the uploaded file.

## Testing and Validation

Uploaded multiple objects to the S3 bucket to verify automatic Lambda invocation.

Tested the integration by uploading different file types.

### Validation Results

- S3 successfully triggered Lambda after object uploads.
- Lambda invocation metrics increased according to the uploaded objects.
- Multiple invocations were recorded.
- CloudWatch logs were verified across existing log streams.
- Object metadata was extracted from the event payload.

### CloudWatch Monitoring

CloudWatch was used to inspect:

- Lambda invocation logs.
- Execution status.
- Request IDs.
- Execution duration.
- Memory utilization.
- Runtime errors.

## Error Handling and Troubleshooting

Intentionally introduced a code failure during testing to understand Lambda runtime errors.

Observed a failed execution through CloudWatch Logs.

Investigated the error and restored the function code.

This exercise helped understand:

- Lambda runtime errors.
- Python code execution failures.
- CloudWatch error reporting.
- The difference between successful invocation and successful execution.

## Important Concepts Learned

1. Event-driven architecture.
2. S3 Event Notifications.
3. Lambda execution environments.
4. IAM execution roles and resource-based permissions.
5. CloudWatch Logs and monitoring.
6. S3 event JSON structure.
7. Python event processing.
8. Lambda invocation metrics.
9. Runtime error troubleshooting.

## Project Structure

```text
automated-s3-file-processing/
│
├── README.md
│
├── lambda/
│   └── lambda_function.py
│
└── screenshots/
    ├── 01-s3-bucket.png
    ├── 02-lambda-function.png
    ├── 03-iam-execution-role.png
    ├── 04-s3-event-notification.png
    ├── 05-lambda-trigger.png
    ├── 06-lambda-code.png
    ├── 07-s3-uploaded-objects.png
    ├── 08-lambda-invocations.png
    └── 09-cloudwatch-logs.png
```

## Screenshots

### 1. S3 Bucket

![S3 Bucket](./screenshots/01-s3-bucket.png)

### 2. Lambda Function

![Lambda Function](./screenshots/02-lambda-function.png)

### 3. Execution Role

![IAM Execution Role](./screenshots/03-iam-execution-role.png)

### 4. S3 Event Logs

![S3 Event Logs](./screenshots/04-s3-event-logs.png)

### 5. Lambda Code

![Lambda Code](./screenshots/05-lambda-code.png)

### 6. S3 Uploaded Objects

![S3 Uploaded Objects](./screenshots/06-s3-uploaded-objects.png)

### 7. CloudWatch Logs

![CloudWatch Logs](./screenshots/07-cloudwatch-logs.png)

## Conclusion

This project demonstrates how AWS services can communicate through event-driven integration without requiring continuously running servers.

Amazon S3 acts as the event source, AWS Lambda performs serverless processing, IAM manages permissions, and CloudWatch provides visibility into function execution.

The project provides a practical foundation for building more complex serverless applications using AWS services.

---

**Technologies:** AWS S3 | AWS Lambda | IAM | Amazon CloudWatch | Python

**Category:** AWS Cloud Computing / Serverless Architecture
