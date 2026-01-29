#!/usr/bin/env python3
"""
AI Assistant - Main Controller
Orchestrates iMessage/Email monitoring, AI responses, and memory management
"""

import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path


class AIAssistant:
    def __init__(self, config_path="config.json"):
        """Initialize the AI Assistant"""
        print("\n" + "="*60)
        print("🤖 BOT JR.")
        print("   AI, simplified.")
        print("="*60 + "\n")
        
        # Load configuration
        self.config = self._load_config(config_path)
        
        # Initialize memory manager
        from memory_manager import MemoryManager
        self.memory = MemoryManager(self.config)
        print("✅ Memory manager initialized")
        
        # Initialize AI connector (Claude or Gemini)
        self.ai = self._init_ai_connector()
        
        # Initialize communication (iMessage or Email)
        self.monitor, self.sender = self._init_communication()
        
        # Initialize command handler
        from command_handler import CommandHandler
        self.commands = CommandHandler(self.memory, self.config, self.ai, self.sender)
        self.commands.monitor = self.monitor  # For debug command
        print("✅ Command handler initialized")
        
        # Get behavior settings
        self.behavior = self.config.get('behavior', {})
        self.cooldown_seconds = self.behavior.get('cooldown_seconds', 5)
        self.max_input_chars = self.behavior.get('max_input_chars', 4000)
        self.warn_on_long_input = self.behavior.get('warn_on_long_input', True)
        
        self.last_response_time = 0
        
        print("\n✅ AI Assistant ready!\n")
    
    def _load_config(self, config_path):
        """Load configuration from JSON file"""
        config_file = Path(config_path)
        
        if not config_file.exists():
            print(f"❌ Config file not found: {config_path}")
            print("   Creating default config.json...")
            raise FileNotFoundError(f"Please create {config_path}")
        
        with open(config_file, 'r') as f:
            config = json.load(f)
        
        print(f"✅ Loaded config from {config_path}")
        return config
    
    def _init_ai_connector(self):
        """Initialize the AI connector based on config"""
        provider = self.config.get('ai_provider', 'claude')
        
        if provider == 'claude':
            from claude_connector import ClaudeConnector
            connector = ClaudeConnector(self.config)
            print(f"✅ Claude API connected ({connector.get_model_name()})")
        elif provider == 'gemini':
            from gemini_connector import GeminiConnector
            connector = GeminiConnector(self.config)
            print(f"✅ Gemini API connected ({connector.get_model_name()})")
        else:
            raise ValueError(f"Unknown AI provider: {provider}")
        
        return connector
    
    def _init_communication(self):
        """Initialize communication method based on config"""
        method = self.config.get('communication_method', 'imessage')
        
        if method == 'imessage':
            from imessage_monitor import iMessageMonitor
            from imessage_sender import iMessageSender
            monitor = iMessageMonitor(self.config)
            sender = iMessageSender(self.config)
            print("✅ iMessage communication ready")
        elif method == 'email':
            from email_monitor import EmailMonitor
            from email_sender import EmailSender
            monitor = EmailMonitor(self.config)
            sender = EmailSender(self.config)
            print("✅ Email communication ready")
        else:
            raise ValueError(f"Unknown communication method: {method}")
        
        return monitor, sender
    
    def _build_system_prompt(self):
        """Build system prompt with memory context"""
        # Base prompt from config
        base_prompt = self.behavior.get(
            'system_prompt',
            "You are a helpful AI assistant accessible via text message. "
            "Keep responses concise and mobile-friendly."
        )
        
        # Add memory context
        memory_context = self.memory.build_context_for_prompt()
        
        if memory_context:
            return f"{base_prompt}\n\n{memory_context}"
        
        return base_prompt
    
    def _check_cooldown(self):
        """Check if we're within cooldown period"""
        cooldown = self.memory.get_setting('cooldown', self.cooldown_seconds)
        if cooldown <= 0:
            return True
        
        elapsed = time.time() - self.last_response_time
        return elapsed >= cooldown
    
    def _process_message(self, message_data):
        """
        Process an incoming message.
        
        Args:
            message_data: Dict with 'text', 'sender', etc.
        """
        text = message_data.get('text', '').strip()
        sender = message_data.get('sender', 'unknown')
        
        if not text:
            return
        
        print(f"\n{'='*60}")
        print(f"📱 Message from: {sender}")
        print(f"💬 Content: {text[:200]}{'...' if len(text) > 200 else ''}")
        print(f"{'='*60}\n")
        
        # Check if it's a command
        if self.commands.is_command(text):
            print("🔧 Processing command...")
            response = self.commands.handle_command(text, sender)
            
            # Check for shutdown request
            if self.commands.shutdown_requested:
                self._send_response(response, sender, message_data)
                self.monitor.stop()
                return
            
            # Check for restart request
            if self.commands.restart_requested:
                self._send_response(response, sender, message_data)
                self.monitor.stop()
                self._restart_self()
                return
            
            self._send_response(response, sender, message_data)
            return
        
        # Check cooldown
        if not self._check_cooldown():
            cooldown = self.memory.get_setting('cooldown', self.cooldown_seconds)
            remaining = cooldown - (time.time() - self.last_response_time)
            print(f"⏳ Cooldown active, {remaining:.1f}s remaining")
            return
        
        # Check message length
        if len(text) > self.max_input_chars:
            if self.warn_on_long_input:
                print(f"⚠️ Long message: {len(text)} chars")
        
        # Save to history
        self.memory.add_to_history('user', text, sender)
        
        # Get response from AI
        print("🤔 Getting AI response...")
        
        system_prompt = self._build_system_prompt()
        history = self.memory.get_history_for_api()
        
        # Remove the message we just added (it's in 'text' already)
        if history and history[-1]['content'] == text:
            history = history[:-1]
        
        response = self.ai.send_message(
            message=text,
            system_prompt=system_prompt,
            conversation_history=history[-10:]  # Last 5 exchanges
        )
        
        print(f"💭 Response: {response[:200]}{'...' if len(response) > 200 else ''}")
        
        # Save response to history
        self.memory.add_to_history('assistant', response)
        
        # Send response
        self._send_response(response, sender, message_data)
        
        # Update cooldown timer
        self.last_response_time = time.time()
    
    def _send_response(self, response, sender, original_message):
        """Send a response via the configured method"""
        print("📤 Sending response...")
        
        method = self.config.get('communication_method', 'imessage')
        
        if method == 'email':
            success = self.sender.send_reply(response, original_message)
        else:
            success = self.sender.send_message(response, sender)
        
        if success:
            print("✅ Response sent!")
        else:
            print("❌ Failed to send response")
    
    def _restart_self(self):
        """Restart the assistant by re-executing the script"""
        import subprocess
        print("\n🔄 Restarting...")
        print("=" * 60)
        
        # Get the path to this script
        script_path = os.path.abspath(__file__)
        
        # Start a new process
        subprocess.Popen([sys.executable, script_path], 
                        start_new_session=True,
                        stdout=subprocess.DEVNULL,
                        stderr=subprocess.DEVNULL)
        
        # Exit this process
        sys.exit(0)
    
    def start(self):
        """Start the AI assistant"""
        method = self.config.get('communication_method', 'imessage')
        provider = self.config.get('ai_provider', 'claude')
        
        print("\n" + "="*60)
        print("🚀 BOT JR. IS RUNNING")
        print("="*60)
        print(f"\n📡 Communication: {method.upper()}")
        print(f"🤖 AI Provider: {provider.upper()}")
        print(f"💾 Memory: {self.memory.memory_dir}")
        print(f"⏱️  Cooldown: {self.cooldown_seconds}s")
        
        print(f"\n📖 Commands: Send /help to see all commands")
        print(f"🛑 Stop: Send /stop or press Ctrl+C")
        print("\n" + "="*60 + "\n")
        
        # Start monitoring
        try:
            self.monitor.start_monitoring(callback=self._process_message)
        except KeyboardInterrupt:
            print("\n👋 Interrupted by user")
        except Exception as e:
            print(f"\n❌ Error: {e}")
            raise
        finally:
            print("\n✅ Bot Jr. stopped")
            print(f"💾 Memory saved to: {self.memory.memory_dir}")


def main():
    """Main entry point"""
    # Check platform for iMessage
    if sys.platform != 'darwin':
        print("⚠️  Warning: iMessage only works on macOS")
        print("   Consider using email communication method instead")
        print()
    
    # Check for config file
    config_path = "config.json"
    if len(sys.argv) > 1:
        config_path = sys.argv[1]
    
    if not os.path.exists(config_path):
        print(f"❌ Config file not found: {config_path}")
        print()
        print("Please create a config.json file or copy the example:")
        print("  cp config.example.json config.json")
        print()
        print("Then edit it with your settings:")
        print("  - Set your phone number in imessage.monitored_contacts")
        print("  - Choose ai_provider: 'claude' or 'gemini'")
        print("  - Set the appropriate API key environment variable")
        sys.exit(1)
    
    # Start assistant
    assistant = AIAssistant(config_path)
    assistant.start()


if __name__ == "__main__":
    main()
