In accounts.py, emails are stripped and lowercased before they are stored or looked up. Please
add `email_taken(email)` to accounts.py that returns True when an account with that email
already exists, matching emails the same way the store does.
