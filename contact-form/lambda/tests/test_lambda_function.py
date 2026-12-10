import json
import pytest

from lambda_function import lambda_handler

# A helper function that returns an example of a valid form submission
def make_valid_submission():
    return {
        "name": "Test User",
        "email": "test@example.com",
        "subject": "Testing the contact form",
        "message": "This is a test message."
    }

# A helper function that takes a form submission (such as the output of the above function) and turns it into JSON
def make_event(data):
    """Build an API Gateway event containing a JSON request body."""
    return {
        "body": json.dumps(data)
    }

def parse_response(response):
    return json.loads(response["body"])


# 1. Valid submission test
def test_valid_submission(ses_mock):
    event = make_event(make_valid_submission())

    response = lambda_handler(event, None)

    assert response["statusCode"] == 200
    assert parse_response(response)["message"] == (
        "Your message has been sent successfully!"
    )

    # Verify that SES was called with the correct sender, recipient and replyTo addresses
    ses_mock.send_email.assert_called_once()

    email_args = ses_mock.send_email.call_args.kwargs

    assert email_args["Source"] == "contact@example.com"
    assert email_args["Destination"]["ToAddresses"] == [
        "recipient@example.com"
    ]
    assert email_args["ReplyToAddresses"] == ["test@example.com"]


# 2. Missing required fields
@pytest.mark.parametrize(
    "field",
    ["name", "email", "subject", "message"]
)
def test_missing_required_field(ses_mock, field):
    submission = make_valid_submission()
    submission[field] = ""

    response = lambda_handler(make_event(submission), None)

    assert response["statusCode"] == 400
    ses_mock.send_email.assert_not_called()


# 3. Invalid email format
@pytest.mark.parametrize(
    "email",
    ["invalid-email", "missing@domain", "two@@example.com", "a b@example.com"]
)
def test_invalid_email(ses_mock, email):
    submission = make_valid_submission()
    submission["email"] = email

    response = lambda_handler(make_event(submission), None)

    assert response["statusCode"] == 400
    ses_mock.send_email.assert_not_called()


# 4. Fields exceeding maximum lengths
@pytest.mark.parametrize(
    ("field", "max_length"),
    [
        ("name", 100),
        ("email", 254),
        ("subject", 150),
        ("message", 5000)
    ]
)
def test_field_exceeds_maximum_length(ses_mock, field, max_length):
    submission = make_valid_submission()
    submission[field] = "a" * (max_length + 1)

    response = lambda_handler(make_event(submission), None)

    assert response["statusCode"] == 400
    ses_mock.send_email.assert_not_called()


# 5. Invalid JSON request
def test_invalid_json(ses_mock):
    event = {"body": "{invalid json"}

    response = lambda_handler(event, None)

    assert response["statusCode"] == 400
    ses_mock.send_email.assert_not_called()


# 6. SES failure
def test_ses_failure(ses_mock):
    ses_mock.send_email.side_effect = Exception("SES error")

    response = lambda_handler(
        make_event(make_valid_submission()),
        None
    )

    assert response["statusCode"] == 500
    assert parse_response(response)["message"] == (
        "Something went wrong. Please try again later."
    )
