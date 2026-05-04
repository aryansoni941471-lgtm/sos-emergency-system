
import os
import smtplib
from email.mime.text import MIMEText
from dotenv import load_dotenv

load_dotenv()

def test_smtp():
    username = os.getenv('MAIL_USERNAME')
    password = os.getenv('MAIL_PASSWORD')
    server = 'smtp.gmail.com'
    port = 587
    
    print(f"Testing SMTP with {username}...")
    
    msg = MIMEText("This is a test email from the SOS system.")
    msg['Subject'] = "SMTP Test"
    msg['From'] = username
    msg['To'] = username # Send to self
    
    try:
        with smtplib.SMTP(server, port) as server:
            server.starttls()
            server.login(username, password)
            server.send_message(msg)
            print("Successfully sent test email!")
    except Exception as e:
        print(f"SMTP Test Failed: {e}")

if __name__ == "__main__":
    test_smtp()
