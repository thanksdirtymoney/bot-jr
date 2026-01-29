#!/usr/bin/env python3
"""
iMessage Monitor - Watches Messages database for new incoming messages
Improved version with better filtering and multi-message support
"""

import sqlite3
import os
import time
import threading
from datetime import datetime


class iMessageMonitor:
    def __init__(self, config):
        """
        Initialize the iMessage monitor
        
        Args:
            config: Configuration dictionary
        """
        imessage_config = config.get('imessage', {})
        
        self.db_path = os.path.expanduser("~/Library/Messages/chat.db")
        self.monitored_contacts = imessage_config.get('monitored_contacts', [])
        self.poll_interval = imessage_config.get('poll_interval', 5)
        
        self.last_processed_id = None
        self.processing_lock = threading.Lock()
        self.is_processing = False
        self._stop_requested = False
    
    def check_database_access(self):
        """Verify we can access the Messages database"""
        if not os.path.exists(self.db_path):
            raise FileNotFoundError(
                f"Messages database not found at {self.db_path}\n"
                "Make sure you're running this on a Mac with Messages app."
            )
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) FROM message LIMIT 1")
            conn.close()
            return True
        except sqlite3.OperationalError as e:
            raise PermissionError(
                "Cannot access Messages database.\n\n"
                "Please grant Full Disk Access to Terminal:\n"
                "1. Open System Preferences > Security & Privacy > Privacy\n"
                "2. Select 'Full Disk Access' from the left sidebar\n"
                "3. Click the lock icon and authenticate\n"
                "4. Click '+' and add Terminal (or your terminal app)\n"
                "5. RESTART Terminal completely\n\n"
                f"Original error: {e}"
            )
    
    def get_new_messages(self):
        """
        Get all new messages since last check.
        Returns list of messages, oldest first.
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            # Build query with proper filtering
            # - Exclude messages from self (is_from_me = 0)
            # - Exclude empty messages
            # - Exclude tapback reactions (they have attributedBody but null text)
            # - Only get messages newer than last processed
            
            query = """
            SELECT 
                message.ROWID as id,
                message.text,
                message.date as apple_date,
                message.is_from_me,
                message.associated_message_type,
                COALESCE(handle.id, 'unknown') as sender
            FROM message
            LEFT JOIN handle ON message.handle_id = handle.ROWID
            WHERE 
                message.is_from_me = 0
                AND message.text IS NOT NULL 
                AND message.text != ''
                AND message.associated_message_type = 0
                AND message.ROWID > ?
            ORDER BY message.date ASC
            """
            
            last_id = self.last_processed_id or 0
            cursor.execute(query, (last_id,))
            rows = cursor.fetchall()
            conn.close()
            
            messages = []
            for row in rows:
                # Convert Apple's timestamp (nanoseconds since 2001-01-01)
                apple_epoch = datetime(2001, 1, 1)
                try:
                    timestamp = apple_epoch.timestamp() + (row['apple_date'] / 1000000000)
                except:
                    timestamp = time.time()
                
                messages.append({
                    'id': row['id'],
                    'text': row['text'],
                    'timestamp': timestamp,
                    'sender': row['sender'],
                    'is_from_me': bool(row['is_from_me'])
                })
            
            return messages
            
        except Exception as e:
            print(f"❌ Error reading messages: {e}")
            return []
    
    def should_process_message(self, message):
        """Check if message should be processed based on contact filter"""
        if not message:
            return False
        
        # If no contacts specified, process all
        if not self.monitored_contacts:
            return True
        
        # Check if sender matches any monitored contact
        sender = message.get('sender', '')
        for contact in self.monitored_contacts:
            # Normalize comparison (remove spaces, lowercase)
            normalized_sender = sender.lower().replace(' ', '').replace('-', '')
            normalized_contact = contact.lower().replace(' ', '').replace('-', '')
            
            if normalized_contact in normalized_sender or normalized_sender in normalized_contact:
                return True
        
        return False
    
    def get_last_message_debug_info(self):
        """Get debug info about the most recent message (for /debug command)"""
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = """
            SELECT 
                message.ROWID as id,
                message.text,
                message.is_from_me,
                COALESCE(handle.id, 'unknown') as sender
            FROM message
            LEFT JOIN handle ON message.handle_id = handle.ROWID
            WHERE message.text IS NOT NULL AND message.text != ''
            ORDER BY message.date DESC
            LIMIT 5
            """
            
            cursor.execute(query)
            rows = cursor.fetchall()
            conn.close()
            
            return [
                {
                    'id': row['id'],
                    'sender': row['sender'],
                    'is_from_me': bool(row['is_from_me']),
                    'preview': row['text'][:50] + '...' if len(row['text']) > 50 else row['text']
                }
                for row in rows
            ]
        except Exception as e:
            return [{'error': str(e)}]
    
    def start_monitoring(self, callback):
        """
        Start monitoring for new messages.
        
        Args:
            callback: Function to call for each new message.
                     Receives message dict: {id, text, timestamp, sender}
        """
        print(f"📱 Starting iMessage monitor...")
        print(f"   Database: {self.db_path}")
        print(f"   Monitoring: {self.monitored_contacts or 'ALL contacts'}")
        print(f"   Poll interval: {self.poll_interval}s")
        print(f"   Press Ctrl+C to stop\n")
        
        # Verify access
        self.check_database_access()
        print("✅ Database access confirmed\n")
        
        # Get current latest message ID to start from
        messages = self.get_new_messages()
        if messages:
            self.last_processed_id = messages[-1]['id']
            print(f"📍 Starting from message ID: {self.last_processed_id}\n")
        else:
            # Get the actual last ID from database
            try:
                conn = sqlite3.connect(self.db_path)
                cursor = conn.cursor()
                cursor.execute("SELECT MAX(ROWID) FROM message")
                result = cursor.fetchone()
                conn.close()
                self.last_processed_id = result[0] or 0
            except:
                self.last_processed_id = 0
        
        self._stop_requested = False
        
        try:
            while not self._stop_requested:
                # Get new messages
                new_messages = self.get_new_messages()
                
                for message in new_messages:
                    if self._stop_requested:
                        break
                    
                    # Update last processed ID
                    self.last_processed_id = message['id']
                    
                    # Check if we should process this message
                    if not self.should_process_message(message):
                        continue
                    
                    print(f"\n📩 New message from {message['sender']}")
                    print(f"   Preview: {message['text'][:80]}{'...' if len(message['text']) > 80 else ''}")
                    
                    # Use lock to prevent concurrent processing
                    with self.processing_lock:
                        if self.is_processing:
                            print("   ⏳ Still processing previous message, queuing...")
                            # In a more complex version, we'd queue this
                            # For now, we'll just process sequentially
                        
                        self.is_processing = True
                        try:
                            callback(message)
                        except Exception as e:
                            print(f"   ❌ Error in callback: {e}")
                        finally:
                            self.is_processing = False
                
                time.sleep(self.poll_interval)
                
        except KeyboardInterrupt:
            print("\n\n👋 Monitoring stopped by user")
        
        print("✅ iMessage monitor stopped")
    
    def stop(self):
        """Request the monitor to stop"""
        self._stop_requested = True


# Test if run directly
if __name__ == "__main__":
    def test_callback(message):
        print(f"Got message: {message}")
    
    config = {
        'imessage': {
            'monitored_contacts': [],
            'poll_interval': 5
        }
    }
    
    monitor = iMessageMonitor(config)
    
    print("Debug info for recent messages:")
    for msg in monitor.get_last_message_debug_info():
        print(f"  {msg}")
