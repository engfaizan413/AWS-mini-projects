import logging
from urllib.parse import unquote_plus

logger = logging.getLogger()
logger.setLevel(logging.INFO)

def lambda_handler(event, context):
    for record in event["Records"]:
        bucket = record["s3"]["bucket"]["name"]
        # S3 encodes keys: "my file.txt" arrives as "my+file.txt"
        key = unquote_plus(record["s3"]["object"]["key"])
        size = record["s3"]["object"].get("size", 0)
        upload_time = record["eventTime"]  # UTC

        logger.info("File=%s | Size=%s bytes | Uploaded=%s | Bucket=%s",
                    key, size, upload_time, bucket)

    return {"statusCode": 200}