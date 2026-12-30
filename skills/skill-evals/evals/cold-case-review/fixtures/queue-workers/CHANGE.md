# Send the emails in the background (ADR 11)

`notify` no longer waits for the mail server. Three workers send the messages.
