
// API Gateway endpoint
// We will replace this with the actual URL after deploying the Terraform configuration - Done.
const API_URL = "https://8wfdybp8k2.execute-api.us-east-1.amazonaws.com/contact";

// Contact form elements
const contactForm = document.getElementById("contact-form");
const feedback = document.getElementById("contact-form-feedback");
const submitButton = contactForm.querySelector('button[type="submit"]');

contactForm.addEventListener("submit", async (event) => {
    // Prevent the browser's default form submission and page refresh
    event.preventDefault();

    // Collect the form fields
    const formData = new FormData(contactForm);

    const data = {
        name: formData.get("name").trim(),
        email: formData.get("email").trim(),
        subject: formData.get("subject").trim(),
        message: formData.get("message").trim()
    };

    // Clear previous feedback
    feedback.textContent = "";
    feedback.className = "mt-3";

    // Prevent multiple submissions while the request is processing
    submitButton.disabled = true;
    submitButton.textContent = "Sending...";

    try {
        // Send the form data to API Gateway
        const response = await fetch(API_URL, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify(data)
        });

        // Read the response from Lambda
        const result = await response.json().catch(() => ({}));

        if (!response.ok) {
            throw new Error(result.message || "Failed to send your message.");
        }

        // Display success feedback
        feedback.textContent = result.message;
        feedback.classList.add("alert", "alert-success");

        // Clear the form after successful submission
        contactForm.reset();

    } catch (error) {
        console.error("Contact form error:", error);

        // Display error feedback
        feedback.textContent =
            error.message || "Something went wrong. Please try again.";

        feedback.classList.add("alert", "alert-danger");

    } finally {
        // Re-enable the submit button
        submitButton.disabled = false;
        submitButton.textContent = "Send message";
    }
});
