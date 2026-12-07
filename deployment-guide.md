# Resume Website hosted on AWS – Step-by-Step Implementation Guide


### Create S3 bucket

First, I created an html file to present my resume in, I used the Bootstrap framework with a CSS file for additional custom styling.

Create a general-purpose S3 bucket through the management console, keep ACLs disabled as we will use a bucket policy to manage access.

Then, uncheck all the "Block public access" checkboxes as we will need my resume to be public, and make sure to check the acknowledgment box:

<img src="docs/screenshots/unblock-public-access.png" />

Leave bucket versioning disabled, and the default encryption setting (SSE-S3), and click on "Create bucket".

Once the the bucket is created, we navigate to the "Properties" tab and scroll all the way to the bottom to enable "Static website hosting":

<img src="docs/screenshots/enable-static-website-hosting.png" />

Now we can upload our html and css files to the bucket:

<img src="docs/screenshots/upload-html-css.png" />

Lastly, we will navigate to the "Permissions" tab of our bucket and add the following bucket policy to allow any prnicipal to read objects from the bucket:
```bash
{
    "Version": "2012-10-17",
    "Statement": [
        {
            "Sid": "PublicAccess",
            "Effect": "Allow",
            "Principal": "*",
            "Action": "s3:GetObject",
            "Resource": "arn:aws:s3:::<MY-BUCKET-NAME>/*"
        }
    ]
}
```

Now, our static website is accessible through the bucket website endpoint, but we have 2 issues:
1. First, since this bucket is in the us-east-1 region, it is available with optimal performance in that region, but lower performance in farther regions.
2. Second, and this is the main issue, our website is only accessible through a non-secure connection (http) so data isn't encrypted in transit.

These 2 issues can be solved through a CDN that caches content close to end users, lowering latency, reducing server strain and allowing us to add a certificate to use HTTPS, which is why we will now create a CloudFront distribution using our S3 bucket as the origin.

### Create CloudFront distribution

First, we will register a domain that we will point to our CloudFront distribution, therefore we'll navigate to the Route53 console and click on "Register a domain".

I chose the available domain name bisankadry.link, filled in the required contact details and submitted the request.

<img src="docs/screenshots/register-domain.png" />

Then, I made sure to verify my identity through the email I received from Amazon Registrar:

<img src="docs/screenshots/verify-email-for-domain.png" />

Now that our domain is ready and AWS has created a hosted zone for it, we will go on to create the CloudFront distriution through the CloudFront console.

After clicking on "Create distribution", we will choose a name and write an optional description:

<img src="docs/screenshots/distribution-name.png" />

Then under the Domain section, we will enter our domain name which we registered earlier through Route53 and click on "Check domain":

<img src="docs/screenshots/add-domain-to-cdn.png" />

Click on next, select "Amazon S3" for the Origin type, and under the S3 origin field, choose our bucket:

<img src="docs/screenshots/choose-origin.png" />

To ensure that our distibution can access our S3 origin bucket, we will keep the "Allow private S3 bucket access to CloudFront" box checked.

Because we don't have any specific special requirements for these settings, we will also keep the default recommended origin and cache settings:

<img src="docs/screenshots/use-recommended-setting.png" />

These settings include things such as "Redirect HTTP to HTTPS" for the viewer protocol policy which is a best practice to ensure secure connections, and CachingOptimized for our cache policy which is a managed policy with default minimum and maximum TTL values recommended for S3 origins.

We will then click on Next, here we can see that WAF protections are included automatically and we can  click on next again.

<img src="docs/screenshots/WAF-security.png" />

In this step, we can let CloudFront automatically create a TLS certificate for our domain to ensure secure connections:

<img src="docs/screenshots/get-tls-cert.png" />

Once the certificate is provisioned, the DNS records in our hosted zone are updated and then our certificate is also validated by ACM, we can click on Next.

<img src="docs/screenshots/cert-created.png" />

After reviewing our configurations we can click on "Create distribution".

Once it's created, we will click on "Edit" under the settings section in the "General" tab of the distriution. Here we will be able to edit an additional setting which wasn't availble on creation: we will set the Default root object to our resume html file called index.html and click on "Save changes".

<img src="docs/screenshots/default-root-object.png" />

Now we will navigate to our hosted zone in the Route53 console, and click on "Create record" to create an Alias record pointing our root domain at our distribution.

Using the "Quick create" as our Record creation method, we will create a new A record and toggle the "Alias" field (as we will use the distribution's DNS name and not an IP address), then choose the CloudFront distribution we just created and "Simple routing" for our Routing policy:

<img src="docs/screenshots/create-A-record.png" />

Once our record is created, or domain bisankadry.link successfully opens my resume!

### Configure SES identities

To my resume website, I want to add a contact form that allows visitors to send me a message directly through the website. To do that, we will need to add the recipient Email (my email) and my domain as verified identities in Amazon SES so that it can use the domain as a sending address and send the messages from the contact form to my personal inbox.

Through the SES console, we navigate to Identities and click on "Create identity". For Identity type we will choose "Email address" and entermy personal email in the Email address field:

<img src="docs/screenshots/email-identity.png" />

After clicking on "Create identity", we will verify the identity through the email received to my inbox.

Once our first identity is verified, we will go on to create our next identity, this time choosing "Domain" for the Identity type, entering our domain in the Domain field, and checking the "Use a custom MAIL FROM domain" checkbox.

For "Behavior on MX failure" we will keep the default selection and enable SES to publish the DNS records to Route53 automatically:

<img src="docs/screenshots/domain-identity.png" />

Under the "Advanced DKIM settings" we will keep everything as default:

<img src="docs/screenshots/DKIM-settings.png" />

Lastly, after clicking on "Create identity", we will scroll down to the DMARC section and click on "Publish DNS records". The 3 CNAME records for DKIM and the MX and SPF records for the custom MAIL FROM domain were already published as part of the identity creation.

Now, after pressing the "Check for recommendations" button and ensuring we don't have any recommended actions, we can send a test email through the console to verify that everything is working as expected.

<img src="docs/screenshots/recommendations.png" />

<img src="docs/screenshots/test-email.png" />

The contact form submition will be sent to an API Gateway as our proxy, which will trigger a Lambda function that sends me an email using SES. We want to build this serverless architecture using Terraform, but first we will create an IAM role for Terraform to use. 

### Create Terraform Execution Role

Although I already use "aws login" authentication in my local machine which uses my web console session to create temporary sts credentials, meaning we aren't using any long term credentials such as access keys and we are inheriting my IAM user's MFA from my console login - adhering to security best practices, we still want to ensure least-privilege by restricting Terraform's access to the exact permissions it needs for our project instead of letting it have admin access through my temporary session.

Navigating to the IAM web console, we'll click on "Create role" from the "Roles" tab, and after choosing "Custom trust policy" for the Trusted entity type, we'll add a Json trust policy which allows my user to assume it:

<img src="docs/screenshots/tf-role-trust-policy.png" />

Click on Next, and then Next again as we don't have the permissios policy ready yet, and then I callel the role TerraformExecutionRole and added a description before clicking on "Create role":

<img src="docs/screenshots/tf-exec-role.png" />

Now the role allows my IAM user to assume it, and my user already has admin priviliges, meaning it already has the permission to call sts:AssumeRole so we don't need to explicity allow that.

#### Designing the Terraform's role's permission policy

For Terraform's permission policy, we want to make sure it is able to manage the resources belonging to this project, but not our entire AWS account. It will need to create our resources; the API Gateway and the Lambda function, including the Lambda's execution role and a CloudWatch log group for Lambda as well.

Although we will be sending Emails through SES in this serverless project deployed through Terraform, Terraform itself doesn't actually need SES sending permissions - it only needs to configure the Lambda execution role with those permissions and the Lambda function will use them at runtime.

Since our TerraformExecutionRole is dedicated to this one project and we don't expect to use its permissions for anything else, we will use an inline permissions policy (and not a managed one) for a clear one-to-one relationship.

Lastly, to ensure we don't assign the TerraformExecutionRole with broad permissions to all IAM roles, Lambda functions or log groups using a wildcard in the "Resource" parts of the policy, we want to specify only the resources that Terraform creates.

However, we do not yet have the ARNs of these resources that are yet to be created, and if we specify every resource's name ahead of deployment in order to give the TerraformExecutionRole permissions only on these specific names, we limit the code's flexibility and this means any change in the resource naming will require a change in the permissions policy as well.

For a middle ground between flexibility and security, we will define a fixed prefix as a naming convention for all the resources Terraform will create and give Terraform permissions only on resources with this prefix.

This prefix will be defined in the [locals.tf](contact-form/locals.tf) file:

```bash
locals {
  prefix = "tf-resume-contact-"
}
```

In addition to using a name prefix for the roles Terraform is meant to deploy, as a security best practice regarding the IAM PassRole privilege escalation (and although this is mainly a concern for users passing a role that has more permissions than the user is meant to have), we will use the iam:PassedToService condition key limiting the grant to Lambda, so that the Lambda execution role Terraform creates cannot be handed to other services.

The final permissions policy attached to the IAM role with all the above discussed considerations can be viewed [here](docs/terraform-permissions.json).

Navigating to to TerraformExecutionRole we created earlier, under the "Permissions" tab we will click on "Add permissions" --> "Create inline policy" and switch to the Json view to paste our policy.

Click on Next, I named the policy "TerraformContactFormDeploymentPolicy", and clicked on "Create policy".

<img src="docs/screenshots/tf-permissions-policy.png" />

### Write the Terraform files

#### Terraform initialization and variable definitions

First we'll create our variable files specifying:

1. aws_region - the AWS region where our project resides.
2. website_origin - my website's exact origin, will be used to configure API Gateway CORS so that only this website can call the API from a browser.
3. ses_sender_email - the Email address that appears as the sender of the contact-form notifications.
4. ses_recipient_email - my personal email address where contact-form submissions will be delivered.
5. lambda_runtime - the Python runtime version that will be used when creating the Lambda function that sends the emails.
6. log_retention_days - how long CloudWatch retains the Lambda logs before deleting them, to avoid unnecessary indefinite retention.
7. aws_account_id - my account ID which will be populated through powershell environment variables I will set at the beginning of the powershell session ($env:TF_VAR_aws_account_id = "MY_ACCOUNT_ID")

Once our variables.tf and terraform.tfvars are ready, we'll move on to creating the providers.tf file. 

Since the AWS provider supports aws login credentials directly in version 6.23.0 and later, we will require the version to be 6.x where x>23.

We will also add my account ID under allowed_account_ids to prevent deployment into another AWS account.

We will also add the assume_role block which tells Terraform to assume our dedicated deployment role we created for it instead of using my IAM user's permissions directly.

Lastly, we will specify a session_name to make Terraform sessions identifiable in AWS CloudTrail.

When our providers file is ready, we will open our command prompt (or powershell), ensure we set the environment variable for my account ID, and run 'terraform init' from our tf project directory to download the AWS provider and initialize our Terraform working directory:

<img src="docs/screenshots/terraform-init.png" />

At this point we have the following 4 tf files:

1. providers.tf	- Terraform and AWS provider configuration
2. variables.tf - Input variable declarations
3. terraform.tfvars - Actual variable values
4. locals.tf - Fixed resource naming prefix

#### Main file for AWS resources

Now we will create a main.tf file which creates our AWS resources: The HTTP API Gateway which will trigger the Lambda function on POST requests, the Lambda function itself, a Lambda execution role allowing it to access SES+CloudWatch, and a CloudWatch log group for Lambda.

1. Lambda execution role
First thing, we create an IAM role with a trust policy allowing Lambda to assume it, as this will be our Lambda execution role. Of course, the name of the role uses our local defined prefix.

2. CloudWatch Log Group
Next, we create a CloudWatch log group, its name also uses our defined prefix, and we set the retention to the received variable value.

3. Lambda execution role permissions
Now, we can create the permissions policy we will attach to the Lambda's execution role. It will be granted with 2 permissions:
    - SES sending permission on our already verified domain identity, with a condition ensuring the FromAdress matches the one we received through our variable.
    - Permission to create a log stream and put log events in CloudWatch specifically in the log group we created for it.

4. Lambda function
Also here, the function name starts with the agreed prefix we defined. Then, we attach it to the execution role we've created for it earlier, and define the runtime environment using the matching variable value (python3.12 by default).

We will later write the python code in a file we'll name "lambda_function" and inside it we will define the function to execute when the Lambda function is invoked, we'll call it "lambda_handler". This will be under the separate lambda directory which we will zip for Lambda to use as the deployment package.

As a starting point for our sending email task, I've set the timeout to 10 seconds and the memory size to 128MB.

Of course, we ensure to set the needed environment variables that our python function will need - the sending and receiving email. And lastly, this resource cannot be created unless the execution role's permissions policy and log group have been created first, and we define that through the depends_on key.

5. API Gateway HTTP API
As usual, we use the same prefix in the naming - also for our HTTP API resource. We will set the address type to dualstack as everything else in our project supports both IPv4 and IPv6.

We set the CORS configuration to allow the origin of my resume website which is received as a variable. The allowed method is POST - what we expect when the form is submitted, and the allowed header is content-type, as we expect javascript to send a json with the details filled in the contact form, meaning the content-type header will be present and indicating the json format.

6. API Gateway - Lambda integration
I set the integration type as AWS_PROXY as the gateway should pass the request information to an AWS Service (Lambda) in an event object. We also pass the ARN of our Lambda handler as the integration URI and the POST method as the integration method.

The payload_format_version controls the JSON schema of the event object that API Gateway sends into our Lambda handler, as well as how API Gateway reads the response Lambda sends back. version 2.0 is a cleaner, modernized format designed specifically for HTTP APIs, and in the AWS Management Console, AWS defaults to it. However, the Terraform aws_apigatewayv2_integration resource defaults to 1.0 which is why we explicitly set it to "2.0" to avoid unexpected event formatting mismatches.

7. API Gateway route
After defining our only integration, we want to define a route that matches the contact-form requests (so where the method is POST and the path will be /contact) to forward to our target integration that we just defined.

8. API Gateway default stage
As we don't need a controlled release process for a small contact form or anything that would require more than one stage, I have set one default stage with auto_deploy enabled so the API Gateway automatically deploys configuration changes to that stage.

9. Allow API Gateway to invoke Lambda
Since API Gateway is blocked from triggering our Lambda function by default, we add a resource-based permission to the Lambda function granting the API Gateway service permission to invoke the function, limiting the access to one resource; our API gateway that we just created. I used wildcards for the stages and routes as this simple project has one route and one default stage and both should have access so specification isn't neccessary.


Since we will need our API Gateways endpoint in the javascript that handles the form submission, I made it easy for us to retrieve the endpoint through the outputs file, adding the /contact path to it so it matches the route we created.

### Create Lambda's deployment package

The python code needs to include one simple task of sending an email and returning an appropriate success/failure response.

Before we start writing our python code, we will decide on the fields our form will include: Name, Email address, Subject, and Message.

Now, we can write the function expecting these 4 values, so we can parse the JSON request and extract them as the first thing in our lambda_handler fuction.

All fields will be required fields, so I make sure the function verifies that. In addition I placed some length limits on each field as well as checked that the email address format is correct.

After combining the 4 fields into one variable represnting our email that will be sent, we will use the sender and receipient email addresses we got from Terraform as environment variables to send the email through SES.

I've also created a simple local function that composes the json response it sends back to the API gateway.

Once our lambda_function.py is ready, we want to create our deployment ZIP using this command:

```bash
Compress-Archive -Path .\lambda\lambda_function.py -DestinationPath .\lambda\lambda.zip -Force
```

### Update the frontend

I have added a simple form section at the end of the html page, consisting of the 4 mandatory fields name, email, subject and message. I also added an invisible div element at the end of the form which will display the success/failure message when a form is submitted.

Now we will create the javascript file that handles the html form and sends it to our backend API gateway.
The short js code simply reacts to the submit button by taking the values filled in the form fields and sending them in json format to our gateway endpoint (which we will add once terraform is deployed).

In addition to this main functionality, javascript also ensures the submit button is disabled while the form is sending and renables it after displaying the feedback message - to prevent accidental duplicate submissions.

Once our javascript file is ready we also ensure to refernce it at the end of the body tag in our html file.

After we deploy the resources with terraform and we get the API Gateway endpoint and paste it in our js file, we will upload the js file along with the updated html file to our S3 bucket.

### Checks before Terraform deployment

Now we have everything pieced together:
1. We've created Terraform's execution role through the console, providing it with access to resources containing the "tf-resume-contact-" prefix.
2. We downloaded the AWS provider and defined for terraform the role to assume in our account and the chosen region.
3. We've created our resources (all names including the "tf-resume-contact-" prefix) with implicit dependencies for terraform to infer the creation order in addition to an explicit dependency where necessary.
4. We've created the python deployment package and placed it in our /lambda directory, aligning the ZIP structure with the handler configuration and the path set for filename in the Lambda function.
5. We've added the form to the frontend html file, and created a javascript file that connects it to our API gateway. We ensured our javascript code handles the frontend requests in a way that matches the CORS settings we've set for the API, and the fields match the ones our python expects.
6. We ensured resources will be able to communicate as needed through setting the correct resource-based and identity-based permissions policies.
7. We ensured through the console that our SES identities are verified and sent a successful test email (because SES is in Sandbox we needed also the recipient email as a verified identity, not just the sender).

As a general check, I ran the terraform validate command (not forgetting to set my accountID in the powershell env vars first):

<img src="docs/screenshots/tf-validate.png" />

Then, I ran the terraform plan command to look at the expected deployment before applying:

<img src="docs/screenshots/tf-plan.png" />
<img src="docs/screenshots/tf-plan2.png" />

Terraform successfully accessed my account ID and presented all 9 resources it is expected to create.




<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />
<img src="docs/screenshots/" />




Security concerns I want to address later:

1. Pointing CloudFront at the S3 bucket origin doesn't prevent anyone from accessing the bucket directly which adds a security hole that we need to fill. (with OAC - origin access control - restrict bucket access to CloudFront only instead of keeping it public)

2. Anyone who discovers the API endpoint can call it directly, without using my website. CORS does not prevent that; it is a browser security mechanism, not API authentication. Eventually, I'd like to configure API Gateway throttling to limit excessive requests. We should also consider CAPTCHA or another anti-bot mechanism if the endpoint attracts spam.
CORS restricts which browser origins are allowed to read responses from your API. It does not prevent someone from sending requests using scripts or other HTTP clients. That's acceptable for our initial deployment, but we'll want to consider throttling and spam protection before treating the endpoint as production-hardened.








