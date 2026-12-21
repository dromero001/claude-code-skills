import smtplib


def send(connect, message):
    if not message["To"]:
        raise ValueError("message without recipient")
    server = connect()
    try:
        server.send_message(message)
    except smtplib.SMTPServerDisconnected:
        # The server closes idle connections; one reconnect is enough, a second failure is a real one.
        connect().send_message(message)
