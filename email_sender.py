#!/usr/bin/env python3
"""
Email Sender - Sends email responses
Alternative to iMessage for cross-platform support
"""

import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart


class EmailSender:
    def __init__(self, config):
        """
        Initialize email sender
        
        Args:
            config: Configuration dictionary
        """
        email_config = config.get('email', {})
        
        self.smtp_server = email_config.get('smtp_server', 'smtp.gmail.com')
        self.smtp_port = email_config.get('smtp_port', 587)
        self.email_address = email_config.get('email_address', '')
        self.app_password = email_config.get('app_password', '')
        
        if not self.email_address or not self.app_password:
            raise ValueError(
                "Email configuration incomplete.\n"
                "Set email.email_address and email.app_password in config.json"
            )
    
    def send_message(self, message, recipient, subject=None):
        """
        Send an email response.
        
        Args:
            message: Message text to send
            recipient: Email address to send to
            subject: Email subject (defaults to "AI Assistant Response")
            
        Returns:
            True if successful, False otherwise
        """
        if not recipient:
            print("❌ No recipient specified")
            return False
        
        if not message or not message.strip():
            print("❌ Cannot send empty message")
            return False
        
        subject = subject or "AI Assistant Response"
        
        try:
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_address
            msg['To'] = recipient
            msg['Subject'] = subject
            
            # Add body
            msg.attach(MIMEText(message, 'plain'))
            
            # Connect and send
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_address, self.app_password)
                server.send_message(msg)
            
            print(f"✅ Email sent to {recipient}")
            return True
            
        except smtplib.SMTPAuthenticationError:
            print("❌ Email authentication failed. Check your app password.")
            return False
        except Exception as e:
            print(f"❌ Error sending email: {e}")
            return False
    
    def send_reply(self, message, original_email):
        """
        Send a reply to an email.
        
        Args:
            message: Response message text
            original_email: Original email dict with 'sender' and 'subject'
            
        Returns:
            True if successful, False otherwise
        """
        recipient = original_email.get('sender', '')
        original_subject = original_email.get('subject', '')
        
        # Add "Re:" if not already there
        if original_subject and not original_subject.lower().startswith('re:'):
            subject = f"Re: {original_subject}"
        else:
            subject = original_subject or "AI Assistant Response"
        
        return self.send_message(message, recipient, subject)


# Test if run directly
if __name__ == "__main__":
    config = {
        'email': {
            'smtp_server': 'smtp.gmail.com',
            'email_address': 'your-email@example.com',
            'app_password': 'your-app-password-here'
        }
    }
    
    print("Email sender module loaded.")
    print("To test, update config with real credentials and run:")
    print("  sender = EmailSender(config)")
    print("  sender.send_message('Test message', 'recipient@example.com')")
