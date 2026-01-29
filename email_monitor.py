#!/usr/bin/env python3
"""
Email Monitor - Watches an email inbox for new messages
Alternative to iMessage for cross-platform support
"""

import imaplib
import email
from email.header import decode_header
import time
from datetime import datetime


class EmailMonitor:
    def __init__(self, config):
        """
        Initialize the email monitor
        
        Args:
            config: Configuration dictionary
        """
        email_config = config.get('email', {})
        
        self.imap_server = email_config.get('imap_server', 'imap.gmail.com')
        self.email_address = email_config.get('email_address', '')
        self.app_password = email_config.get('app_password', '')
        self.poll_interval = email_config.get('poll_interval', 10)
        
        if not self.email_address or not self.app_password:
            raise ValueError(
                "Email configuration incomplete.\n\n"
                "In config.json, set:\n"
                "  - email.email_address: your email\n"
                "  - email.app_password: your app-specific password\n\n"
                "For Gmail:\n"
                "1. Enable 2-factor authentication\n"
                "2. Go to: https://myaccount.google.com/apppasswords\n"
                "3. Generate an 'App Password' for 'Mail'\n"
                "4. Use that password (not your regular password)"
            )
        
        self.connection = None
        self.last_seen_uid = None
        self._stop_requested = False
    
    def connect(self):
        """Connect to the IMAP server"""
        try:
            self.connection = imaplib.IMAP4_SSL(self.imap_server)
            self.connection.login(self.email_address, self.app_password)
            self.connection.select('INBOX')
            print(f"✅ Connected to {self.email_address}")
            return True
        except Exception as e:
            raise ConnectionError(
                f"Failed to connect to email: {e}\n\n"
                "Common issues:\n"
                "- Wrong email/password\n"
                "- Need to use App Password (not regular password)\n"
                "- 'Less secure app access' may need to be enabled\n"
                "- Check IMAP is enabled in your email settings"
            )
    
    def disconnect(self):
        """Disconnect from the IMAP server"""
        if self.connection:
            try:
                self.connection.logout()
            except:
                pass
            self.connection = None
    
    def get_new_emails(self):
        """
        Get new unread emails.
        Returns list of email dicts.
        """
        try:
            # Reconnect if needed
            if not self.connection:
                self.connect()
            
            # Search for unread emails
            self.connection.select('INBOX')
            status, messages = self.connection.search(None, 'UNSEEN')
            
            if status != 'OK':
                return []
            
            email_ids = messages[0].split()
            emails = []
            
            for email_id in email_ids:
                # Fetch the email
                status, msg_data = self.connection.fetch(email_id, '(RFC822)')
                
                if status != 'OK':
                    continue
                
                # Parse the email
                raw_email = msg_data[0][1]
                msg = email.message_from_bytes(raw_email)
                
                # Get sender
                sender = msg.get('From', 'unknown')
                # Clean up sender (extract email address)
                if '<' in sender:
                    sender = sender.split('<')[1].split('>')[0]
                
                # Get subject
                subject = msg.get('Subject', '')
                if subject:
                    decoded = decode_header(subject)
                    subject = decoded[0][0]
                    if isinstance(subject, bytes):
                        subject = subject.decode()
                
                # Get body
                body = self._get_email_body(msg)
                
                # Get timestamp
                date_str = msg.get('Date', '')
                try:
                    timestamp = email.utils.parsedate_to_datetime(date_str).timestamp()
                except:
                    timestamp = time.time()
                
                emails.append({
                    'id': email_id.decode() if isinstance(email_id, bytes) else email_id,
                    'sender': sender,
                    'subject': subject,
                    'text': body,
                    'timestamp': timestamp
                })
            
            return emails
            
        except Exception as e:
            print(f"❌ Error checking email: {e}")
            # Try to reconnect
            self.disconnect()
            return []
    
    def _get_email_body(self, msg):
        """Extract plain text body from email message"""
        body = ""
        
        if msg.is_multipart():
            for part in msg.walk():
                content_type = part.get_content_type()
                content_disposition = str(part.get('Content-Disposition', ''))
                
                if content_type == 'text/plain' and 'attachment' not in content_disposition:
                    try:
                        body = part.get_payload(decode=True).decode()
                        break
                    except:
                        pass
        else:
            try:
                body = msg.get_payload(decode=True).decode()
            except:
                body = str(msg.get_payload())
        
        # Clean up the body
        body = body.strip()
        
        # Remove common email signatures and quoted text
        lines = body.split('\n')
        clean_lines = []
        for line in lines:
            # Stop at signature or quoted text
            if line.startswith('--') or line.startswith('>') or line.startswith('On ') and ' wrote:' in line:
                break
            clean_lines.append(line)
        
        return '\n'.join(clean_lines).strip()
    
    def mark_as_read(self, email_id):
        """Mark an email as read"""
        try:
            if self.connection:
                self.connection.store(email_id.encode() if isinstance(email_id, str) else email_id, 
                                     '+FLAGS', '\\Seen')
        except:
            pass
    
    def start_monitoring(self, callback):
        """
        Start monitoring for new emails.
        
        Args:
            callback: Function to call for each new email.
                     Receives email dict: {id, sender, subject, text, timestamp}
        """
        print(f"📧 Starting email monitor...")
        print(f"   Server: {self.imap_server}")
        print(f"   Address: {self.email_address}")
        print(f"   Poll interval: {self.poll_interval}s")
        print(f"   Press Ctrl+C to stop\n")
        
        # Connect
        self.connect()
        
        # Mark all existing as read (start fresh)
        existing = self.get_new_emails()
        for email_msg in existing:
            self.mark_as_read(email_msg['id'])
        print(f"📍 Marked {len(existing)} existing emails as read\n")
        
        self._stop_requested = False
        
        try:
            while not self._stop_requested:
                new_emails = self.get_new_emails()
                
                for email_msg in new_emails:
                    if self._stop_requested:
                        break
                    
                    print(f"\n📩 New email from {email_msg['sender']}")
                    print(f"   Subject: {email_msg['subject']}")
                    print(f"   Preview: {email_msg['text'][:80]}...")
                    
                    try:
                        callback(email_msg)
                    except Exception as e:
                        print(f"   ❌ Error in callback: {e}")
                    
                    # Mark as read so we don't process again
                    self.mark_as_read(email_msg['id'])
                
                time.sleep(self.poll_interval)
                
        except KeyboardInterrupt:
            print("\n\n👋 Monitoring stopped by user")
        finally:
            self.disconnect()
        
        print("✅ Email monitor stopped")
    
    def stop(self):
        """Request the monitor to stop"""
        self._stop_requested = True


# Test if run directly
if __name__ == "__main__":
    def test_callback(email_msg):
        print(f"Got email: {email_msg}")
    
    config = {
        'email': {
            'imap_server': 'imap.gmail.com',
            'email_address': 'your-email@example.com',
            'app_password': 'your-app-password-here',
            'poll_interval': 10
        }
    }
    
    print("Email monitor module loaded.")
    print("To test, update config with real credentials and run:")
    print("  monitor = EmailMonitor(config)")
    print("  monitor.start_monitoring(test_callback)")
