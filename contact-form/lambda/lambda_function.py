
import json
import os
import re
import logging
import textwrap
import boto3 # type: ignore -- included in Lambda's Python runtime

logger = logging.getLogger()
logger.setLevel(logging.INFO)

# SES client
ses = boto3.client("ses")

# Configuration from Lambda environment variables
SENDER_EMAIL = os.environ["SENDER_EMAIL"]
RECIPIENT_EMAIL = os.environ["RECIPIENT_EMAIL"]


def response(status_code, body):
    """Return a JSON response to API Gateway."""
    return {
        "statusCode": status_code,
        "headers": {
            "Content-Type": "application/json"
        },
        "body": json.dumps(body)
    }


def lambda_handler(event, context):

    try:
        # Parse the incoming JSON request
        body = json.loads(event.get("body") or "{}")

        # Extract form fields
        name = body.get("name", "").strip()
        email = body.get("email", "").strip()
        subject = body.get("subject", "").strip()
        message = body.get("message", "").strip()

        # Validate required fields
        if not all([name, email, subject, message]):
            return response(400, {
                "message": "All fields are required."
            })

        # Validate field lengths
        if (
            len(name) > 100
            or len(email) > 254
            or len(subject) > 150
            or len(message) > 5000
        ):
            return response(400, {
                "message": "One or more fields exceed the allowed length."
            })

        # Basic email format validation
        email_pattern = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"

        if not re.match(email_pattern, email):
            return response(400, {
                "message": "Please provide a valid email address."
            })

        # Construct the notification email
        email_body = textwrap.dedent(f"""\
            New contact form submission

            Name: {name}
            Email: {email}
            Subject: {subject}

            Message:
            {message}
        """)

        # Send email using Amazon SES
        ses.send_email(
            Source=SENDER_EMAIL,
            Destination={
                "ToAddresses": [RECIPIENT_EMAIL]
            },
            ReplyToAddresses=[email],
            Message={
                "Subject": {
                    "Data": "New contact form submission",
                    "Charset": "UTF-8"
                },
                "Body": {
                    "Text": {
                        "Data": email_body,
                        "Charset": "UTF-8"
                    }
                }
            }
        )

        logger.info("Contact form email sent successfully.")

        return response(200, {
            "message": "Your message has been sent successfully!"
        })

    except (json.JSONDecodeError, AttributeError):
        return response(400, {
            "message": "Invalid request."
        })

    except Exception:
        logger.exception("Error processing contact form submission.")

        return response(500, {
            "message": "Something went wrong. Please try again later."
        })
