#!/usr/bin/env python3
"""
Command Handler - Processes special commands (starting with /)
Supports aliases and provides help documentation
"""


class CommandHandler:
    def __init__(self, memory_manager, config, ai_connector, sender):
        """
        Initialize command handler
        
        Args:
            memory_manager: MemoryManager instance
            config: Configuration dictionary
            ai_connector: Claude or Gemini connector instance
            sender: iMessage or Email sender instance
        """
        self.memory = memory_manager
        self.config = config
        self.ai = ai_connector
        self.sender = sender
        self.monitor = None  # Set by main.py
        
        # Command definitions: {command: (handler_method, description, usage)}
        self.commands = {
            'help': (self._cmd_help, 'Show all commands', '/help'),
            'status': (self._cmd_status, 'Show current settings', '/status'),
            'memory': (self._cmd_memory, 'Show saved memories', '/memory'),
            'remember': (self._cmd_remember, 'Save something to memory', '/remember [text]'),
            'forget': (self._cmd_forget, 'Remove from memory', '/forget [text]'),
            'forgetall': (self._cmd_forgetall, 'Clear all memories', '/forgetall'),
            'clear': (self._cmd_clear, 'Clear conversation history', '/clear'),
            'new': (self._cmd_new, 'Start fresh (keeps memories)', '/new'),
            'personality': (self._cmd_personality, 'Set custom personality', '/personality [text]'),
            'brief': (self._cmd_brief, 'Switch to short responses', '/brief'),
            'detailed': (self._cmd_detailed, 'Switch to longer responses', '/detailed'),
            'reset': (self._cmd_reset, 'Reset to default behavior', '/reset'),
            'cooldown': (self._cmd_cooldown, 'Set response delay', '/cooldown [seconds]'),
            'cost': (self._cmd_cost, 'Show estimated API cost', '/cost'),
            'debug': (self._cmd_debug, 'Show debug info', '/debug'),
            'time': (self._cmd_time, 'Show current time', '/time'),
            'export': (self._cmd_export, 'Export memories to file', '/export'),
            'restart': (self._cmd_restart, 'Restart assistant', '/restart'),
            'stop': (self._cmd_stop, 'Shutdown assistant', '/stop'),
        }
        
        # Aliases
        self.aliases = {
            '?': 'help',
            'h': 'help',
            's': 'status',
            'mem': 'memory',
            'r': 'remember',
            'f': 'forget',
        }
        
        # Flag for shutdown request
        self.shutdown_requested = False
        self.restart_requested = False
    
    def is_command(self, text):
        """Check if text is a command"""
        return text.strip().startswith('/')
    
    def parse_command(self, text):
        """
        Parse command text into command name and arguments.
        
        Returns:
            (command_name, arguments_string) or (None, None) if invalid
        """
        text = text.strip()
        if not text.startswith('/'):
            return None, None
        
        # Remove the leading /
        text = text[1:]
        
        # Split into command and args
        parts = text.split(None, 1)
        command = parts[0].lower() if parts else ''
        args = parts[1] if len(parts) > 1 else ''
        
        # Check aliases
        if command in self.aliases:
            command = self.aliases[command]
        
        return command, args
    
    def handle_command(self, text, sender=None):
        """
        Handle a command and return response text.
        
        Args:
            text: Full command text (including /)
            sender: Sender identifier (for replies)
            
        Returns:
            Response text to send back
        """
        command, args = self.parse_command(text)
        
        if not command:
            return "❌ Invalid command. Try /help"
        
        if command not in self.commands:
            return f"❌ Unknown command: /{command}\nTry /help for list of commands"
        
        handler, description, usage = self.commands[command]
        
        try:
            return handler(args, sender)
        except Exception as e:
            return f"❌ Error executing /{command}: {str(e)}"
    
    # ==================== COMMAND HANDLERS ====================
    
    def _cmd_help(self, args, sender):
        """Show help"""
        lines = ["📖 Available Commands:\n"]
        
        for cmd, (handler, desc, usage) in sorted(self.commands.items()):
            lines.append(f"  {usage}")
            lines.append(f"    → {desc}\n")
        
        lines.append("\n💡 Shortcuts:")
        lines.append("  /? or /h → /help")
        lines.append("  /s → /status")
        lines.append("  /mem → /memory")
        lines.append("  /r → /remember")
        lines.append("  /f → /forget")
        
        return '\n'.join(lines)
    
    def _cmd_status(self, args, sender):
        """Show current status"""
        stats = self.memory.get_stats()
        settings = stats.get('settings', {})
        
        style = settings.get('response_style', 'balanced')
        personality = settings.get('personality', 'Default')
        cooldown = settings.get('cooldown', self.config.get('behavior', {}).get('cooldown_seconds', 5))
        
        provider = self.config.get('ai_provider', 'claude')
        model = self.ai.get_model_name() if hasattr(self.ai, 'get_model_name') else 'Unknown'
        
        lines = [
            "⚙️ Current Status:",
            f"",
            f"🤖 AI: {provider.title()} ({model})",
            f"💬 Style: {style}",
            f"🎭 Personality: {personality[:50]}..." if len(str(personality)) > 50 else f"🎭 Personality: {personality}",
            f"⏱️ Cooldown: {cooldown}s",
            f"",
            f"📚 Memories: {stats['memories_count']}",
            f"💬 History: {stats['history_count']} messages",
            f"📁 Storage: {stats['memory_directory']}",
        ]
        
        return '\n'.join(lines)
    
    def _cmd_memory(self, args, sender):
        """Show memories"""
        memories = self.memory.get_memories()
        
        if not memories:
            return "📭 No memories saved yet.\n\nUse /remember [text] to save something."
        
        lines = [f"📚 Saved Memories ({len(memories)}):\n"]
        
        for i, mem in enumerate(memories, 1):
            text = mem['text']
            if len(text) > 100:
                text = text[:100] + "..."
            lines.append(f"{i}. {text}")
        
        lines.append(f"\n💡 Use /forget [text] to remove a memory")
        
        return '\n'.join(lines)
    
    def _cmd_remember(self, args, sender):
        """Save to memory"""
        if not args:
            return "❌ Please specify what to remember.\n\nUsage: /remember [text]\nExample: /remember I prefer short responses"
        
        self.memory.remember(args)
        return f"✅ Saved to memory:\n\"{args}\""
    
    def _cmd_forget(self, args, sender):
        """Forget something"""
        if not args:
            return "❌ Please specify what to forget.\n\nUsage: /forget [text]\nExample: /forget short responses"
        
        if self.memory.forget(args):
            return f"✅ Removed memories containing: \"{args}\""
        else:
            return f"❌ No memories found containing: \"{args}\""
    
    def _cmd_forgetall(self, args, sender):
        """Clear all memories"""
        if args.lower() == 'confirm':
            self.memory.forget_all()
            return "✅ All memories cleared."
        else:
            return "⚠️ This will delete ALL saved memories.\n\nTo confirm, send: /forgetall confirm"
    
    def _cmd_clear(self, args, sender):
        """Clear conversation history"""
        self.memory.clear_history()
        if hasattr(self.ai, 'reset_usage_tracking'):
            self.ai.reset_usage_tracking()
        return "✅ Conversation history cleared.\n\nMemories are preserved. Use /forgetall to clear those too."
    
    def _cmd_new(self, args, sender):
        """Start fresh conversation"""
        self.memory.clear_history()
        return "✅ Started fresh conversation.\n\nYour memories are still saved."
    
    def _cmd_personality(self, args, sender):
        """Set personality"""
        if not args:
            current = self.memory.get_setting('personality', 'Default (helpful, concise)')
            return f"🎭 Current personality:\n\"{current}\"\n\nTo change: /personality [description]\nExample: /personality Be sarcastic and use lots of emoji"
        
        self.memory.set_setting('personality', args)
        return f"✅ Personality updated:\n\"{args}\""
    
    def _cmd_brief(self, args, sender):
        """Switch to brief mode"""
        self.memory.set_setting('response_style', 'brief')
        return "✅ Switched to brief mode.\n\nResponses will be 1-3 sentences max."
    
    def _cmd_detailed(self, args, sender):
        """Switch to detailed mode"""
        self.memory.set_setting('response_style', 'detailed')
        return "✅ Switched to detailed mode.\n\nResponses will be comprehensive with examples."
    
    def _cmd_reset(self, args, sender):
        """Reset to defaults"""
        self.memory.set_setting('personality', None)
        self.memory.set_setting('response_style', 'balanced')
        self.memory.set_setting('cooldown', self.config.get('behavior', {}).get('cooldown_seconds', 5))
        return "✅ Reset to default settings.\n\nPersonality: Default\nStyle: Balanced\nMemories preserved."
    
    def _cmd_cooldown(self, args, sender):
        """Set cooldown"""
        if not args:
            current = self.memory.get_setting('cooldown', self.config.get('behavior', {}).get('cooldown_seconds', 5))
            return f"⏱️ Current cooldown: {current} seconds\n\nTo change: /cooldown [seconds]\nExample: /cooldown 10\nUse /cooldown 0 to disable"
        
        try:
            seconds = int(args)
            if seconds < 0:
                return "❌ Cooldown cannot be negative"
            
            self.memory.set_setting('cooldown', seconds)
            
            if seconds == 0:
                return "✅ Cooldown disabled.\n\n⚠️ Warning: This may increase API costs if you send many messages quickly."
            else:
                return f"✅ Cooldown set to {seconds} seconds."
        except ValueError:
            return "❌ Please enter a number.\n\nExample: /cooldown 10"
    
    def _cmd_cost(self, args, sender):
        """Show cost estimate"""
        if hasattr(self.ai, 'estimate_session_cost'):
            cost_info = self.ai.estimate_session_cost()
            
            lines = [
                "💰 Session Cost Estimate:",
                f"",
                f"📥 Input: ~{cost_info.get('input_tokens', 0):,} tokens",
                f"📤 Output: ~{cost_info.get('output_tokens', 0):,} tokens",
                f"💵 Estimated: ${cost_info.get('estimated_cost_usd', 0):.4f}",
                f"",
                f"🤖 Model: {cost_info.get('model', 'Unknown')}",
            ]
            
            if 'note' in cost_info:
                lines.append(f"📝 {cost_info['note']}")
            
            return '\n'.join(lines)
        else:
            return "❌ Cost tracking not available for this AI provider"
    
    def _cmd_debug(self, args, sender):
        """Show debug info"""
        lines = ["🔧 Debug Info:\n"]
        
        # Show recent messages from monitor if available
        if self.monitor and hasattr(self.monitor, 'get_last_message_debug_info'):
            recent = self.monitor.get_last_message_debug_info()
            lines.append("📨 Recent messages in database:")
            for msg in recent[:5]:
                if 'error' in msg:
                    lines.append(f"  Error: {msg['error']}")
                else:
                    direction = "→ SENT" if msg.get('is_from_me') else "← RECV"
                    lines.append(f"  {direction} | {msg.get('sender', '?')} | {msg.get('preview', '?')}")
            lines.append("")
        
        # Show config info
        lines.append(f"⚙️ Communication: {self.config.get('communication_method', 'unknown')}")
        lines.append(f"🤖 AI Provider: {self.config.get('ai_provider', 'unknown')}")
        
        imessage_config = self.config.get('imessage', {})
        contacts = imessage_config.get('monitored_contacts', [])
        lines.append(f"📱 Monitored: {contacts or 'ALL'}")
        
        lines.append(f"\n💡 Use this to verify your sender ID matches the config")
        
        return '\n'.join(lines)
    
    def _cmd_time(self, args, sender):
        """Show current time"""
        from datetime import datetime
        now = datetime.now()
        return f"🕐 {now.strftime('%A, %B %d, %Y')}\n⏰ {now.strftime('%I:%M %p')}"
    
    def _cmd_export(self, args, sender):
        """Export memories"""
        try:
            filepath = self.memory.export_all()
            return f"✅ Memories exported to:\n{filepath}"
        except Exception as e:
            return f"❌ Export failed: {str(e)}"
    
    def _cmd_restart(self, args, sender):
        """Restart the assistant"""
        self.restart_requested = True
        return "🔄 Restarting Bot Jr...\n\nThis will take a few seconds."
    
    def _cmd_stop(self, args, sender):
        """Stop the assistant"""
        self.shutdown_requested = True
        return "👋 Shutting down Bot Jr...\n\nYour memories are saved. Run main.py to start again."


# Test if run directly
if __name__ == "__main__":
    print("Command handler module loaded.")
    print("Available commands:")
    
    # Create a dummy handler to show commands
    class DummyMem:
        def get_stats(self): return {'memories_count': 0, 'history_count': 0, 'settings': {}, 'memory_directory': '/tmp'}
        def get_memories(self): return []
        def get_setting(self, k, d=None): return d
    
    handler = CommandHandler(DummyMem(), {}, None, None)
    
    for cmd, (_, desc, usage) in sorted(handler.commands.items()):
        print(f"  {usage:25} - {desc}")
