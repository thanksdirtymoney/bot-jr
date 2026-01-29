#!/usr/bin/env python3
"""
iMessage Sender - Sends iMessages using AppleScript
Improved version with proper escaping for all edge cases
"""

import subprocess
import re


class iMessageSender:
    def __init__(self, config):
        """
        Initialize iMessage sender
        
        Args:
            config: Configuration dictionary
        """
        imessage_config = config.get('imessage', {})
        contacts = imessage_config.get('monitored_contacts', [])
        self.default_recipient = contacts[0] if contacts else None
    
    def _escape_for_applescript(self, text):
        """
        Properly escape text for AppleScript string embedding.
        Handles newlines, quotes, backslashes, and special characters.
        """
        # Replace backslashes first (order matters!)
        text = text.replace('\\', '\\\\')
        
        # Replace double quotes
        text = text.replace('"', '\\"')
        
        # Replace newlines with AppleScript line breaks
        # We'll use a different approach - set the message via 'text' variable
        # to handle newlines properly
        
        return text
    
    def _escape_for_shell(self, text):
        """
        Escape text for shell command.
        Uses base64 encoding to avoid all escaping issues.
        """
        import base64
        return base64.b64encode(text.encode('utf-8')).decode('ascii')
    
    def send_message(self, message, recipient=None):
        """
        Send an iMessage
        
        Args:
            message: Message text to send (can contain newlines, quotes, etc.)
            recipient: Phone number or email (uses default if None)
            
        Returns:
            True if successful, False otherwise
        """
        recipient = recipient or self.default_recipient
        
        if not recipient:
            print("❌ No recipient specified")
            return False
        
        if not message or not message.strip():
            print("❌ Cannot send empty message")
            return False
        
        # Method: Use osascript with stdin to avoid escaping issues
        # This is more reliable than embedding the message in the script
        
        applescript = f'''
        on run argv
            set theMessage to item 1 of argv
            set theRecipient to item 2 of argv
            
            tell application "Messages"
                set targetService to 1st service whose service type = iMessage
                set targetBuddy to buddy theRecipient of targetService
                send theMessage to targetBuddy
            end tell
        end run
        '''
        
        try:
            # Run AppleScript with arguments passed directly
            result = subprocess.run(
                ['osascript', '-e', applescript, message, recipient],
                capture_output=True,
                text=True,
                timeout=15
            )
            
            if result.returncode == 0:
                print(f"✅ Message sent to {recipient}")
                return True
            else:
                # Try alternative method if first fails
                return self._send_message_alternative(message, recipient)
                
        except subprocess.TimeoutExpired:
            print("❌ Timeout sending message")
            return False
        except Exception as e:
            print(f"❌ Error sending message: {e}")
            return self._send_message_alternative(message, recipient)
    
    def _send_message_alternative(self, message, recipient):
        """
        Alternative send method using direct AppleScript embedding.
        Used as fallback if the argv method fails.
        """
        # For the embedded method, we need to handle newlines specially
        # AppleScript uses 'return' or 'linefeed' for newlines
        
        # Escape the message
        escaped = self._escape_for_applescript(message)
        
        # Replace newlines with AppleScript return character
        # Using string concatenation with 'return' keyword
        lines = escaped.split('\n')
        if len(lines) > 1:
            # Build message with returns
            message_parts = [f'"{line}"' for line in lines]
            message_expr = ' & return & '.join(message_parts)
        else:
            message_expr = f'"{escaped}"'
        
        applescript = f'''
        tell application "Messages"
            set targetService to 1st service whose service type = iMessage
            set targetBuddy to buddy "{recipient}" of targetService
            set theMessage to {message_expr}
            send theMessage to targetBuddy
        end tell
        '''
        
        try:
            result = subprocess.run(
                ['osascript', '-e', applescript],
                capture_output=True,
                text=True,
                timeout=15
            )
            
            if result.returncode == 0:
                print(f"✅ Message sent to {recipient} (alt method)")
                return True
            else:
                print(f"❌ Failed to send: {result.stderr}")
                return False
                
        except Exception as e:
            print(f"❌ Alternative send also failed: {e}")
            return False
    
    def send_chunked_message(self, message, recipient=None, chunk_size=1500):
        """
        Send a long message in chunks.
        Useful for very long responses that might fail as single messages.
        
        Args:
            message: Full message text
            recipient: Phone number or email
            chunk_size: Maximum characters per chunk
            
        Returns:
            True if all chunks sent successfully
        """
        recipient = recipient or self.default_recipient
        
        if len(message) <= chunk_size:
            return self.send_message(message, recipient)
        
        # Split into chunks at word boundaries
        chunks = []
        current_chunk = ""
        
        for word in message.split():
            if len(current_chunk) + len(word) + 1 <= chunk_size:
                current_chunk += (" " if current_chunk else "") + word
            else:
                if current_chunk:
                    chunks.append(current_chunk)
                current_chunk = word
        
        if current_chunk:
            chunks.append(current_chunk)
        
        # Send each chunk
        total = len(chunks)
        for i, chunk in enumerate(chunks):
            if total > 1:
                chunk = f"[{i+1}/{total}] {chunk}"
            
            if not self.send_message(chunk, recipient):
                return False
            
            # Small delay between chunks
            if i < total - 1:
                import time
                time.sleep(0.5)
        
        return True


# Test if run directly
if __name__ == "__main__":
    config = {
        'imessage': {
            'monitored_contacts': []
        }
    }
    
    sender = iMessageSender(config)
    
    # Test escaping
    test_messages = [
        "Simple message",
        "Message with \"quotes\"",
        "Message with 'single quotes'",
        "Message with\nnewlines\nin it",
        "Message with \\ backslashes \\",
        "Complex: \"Hello\"\nNew line\n'Quoted' and \\escaped\\"
    ]
    
    print("Testing message escaping:")
    for msg in test_messages:
        escaped = sender._escape_for_applescript(msg)
        print(f"Original: {repr(msg)}")
        print(f"Escaped:  {repr(escaped)}")
        print()
