#!/usr/bin/env python3
"""
Memory Manager - Persistent storage for AI assistant
Handles preferences, tasks, conversation history, and custom memories
"""

import json
import os
from datetime import datetime
from pathlib import Path


class MemoryManager:
    def __init__(self, config):
        """
        Initialize memory manager
        
        Args:
            config: Configuration dictionary with memory settings
        """
        memory_config = config.get('memory', {})
        memory_dir = memory_config.get('directory', '~/.ai_assistant_memory')
        
        self.memory_dir = Path(os.path.expanduser(memory_dir))
        self.memory_dir.mkdir(parents=True, exist_ok=True)
        
        self.max_history = memory_config.get('max_history_messages', 50)
        self.max_context_tokens = memory_config.get('max_context_tokens', 2000)
        
        # Memory files
        self.memories_file = self.memory_dir / "memories.json"
        self.preferences_file = self.memory_dir / "preferences.json"
        self.history_file = self.memory_dir / "conversation_history.json"
        self.settings_file = self.memory_dir / "user_settings.json"
    
    # ==================== MEMORIES (User-saved facts) ====================
    
    def remember(self, text):
        """Save a memory"""
        memories = self._load_file(self.memories_file)
        if 'items' not in memories:
            memories['items'] = []
        
        memory_entry = {
            'text': text,
            'saved_at': datetime.now().isoformat()
        }
        memories['items'].append(memory_entry)
        self._save_file(self.memories_file, memories)
        return True
    
    def forget(self, search_text):
        """Remove a memory containing the search text"""
        memories = self._load_file(self.memories_file)
        if 'items' not in memories:
            return False
        
        original_count = len(memories['items'])
        memories['items'] = [
            m for m in memories['items'] 
            if search_text.lower() not in m['text'].lower()
        ]
        
        if len(memories['items']) < original_count:
            self._save_file(self.memories_file, memories)
            return True
        return False
    
    def forget_all(self):
        """Clear all memories"""
        self._save_file(self.memories_file, {'items': []})
    
    def get_memories(self):
        """Get all saved memories"""
        memories = self._load_file(self.memories_file)
        return memories.get('items', [])
    
    # ==================== PREFERENCES (Behavior settings) ====================
    
    def set_preference(self, key, value):
        """Set a preference"""
        prefs = self._load_file(self.preferences_file)
        prefs[key] = {
            'value': value,
            'updated_at': datetime.now().isoformat()
        }
        self._save_file(self.preferences_file, prefs)
    
    def get_preference(self, key, default=None):
        """Get a preference value"""
        prefs = self._load_file(self.preferences_file)
        if key in prefs:
            return prefs[key].get('value', default)
        return default
    
    def get_all_preferences(self):
        """Get all preferences"""
        return self._load_file(self.preferences_file)
    
    # ==================== CONVERSATION HISTORY ====================
    
    def add_to_history(self, role, content, sender=None):
        """Add a message to conversation history"""
        history = self._load_file(self.history_file)
        if 'messages' not in history:
            history['messages'] = []
        
        entry = {
            'role': role,
            'content': content,
            'timestamp': datetime.now().isoformat()
        }
        if sender:
            entry['sender'] = sender
        
        history['messages'].append(entry)
        
        # Trim to max history
        if len(history['messages']) > self.max_history:
            history['messages'] = history['messages'][-self.max_history:]
        
        self._save_file(self.history_file, history)
    
    def get_history(self, limit=None):
        """Get conversation history"""
        history = self._load_file(self.history_file)
        messages = history.get('messages', [])
        if limit:
            return messages[-limit:]
        return messages
    
    def clear_history(self):
        """Clear conversation history"""
        self._save_file(self.history_file, {'messages': []})
    
    def get_history_for_api(self):
        """Get history formatted for Claude/Gemini API"""
        messages = self.get_history()
        return [
            {'role': m['role'], 'content': m['content']}
            for m in messages
            if m['role'] in ('user', 'assistant')
        ]
    
    # ==================== USER SETTINGS (Runtime config) ====================
    
    def set_setting(self, key, value):
        """Set a runtime setting (cooldown, style, etc.)"""
        settings = self._load_file(self.settings_file)
        settings[key] = value
        self._save_file(self.settings_file, settings)
    
    def get_setting(self, key, default=None):
        """Get a runtime setting"""
        settings = self._load_file(self.settings_file)
        return settings.get(key, default)
    
    def get_all_settings(self):
        """Get all runtime settings"""
        return self._load_file(self.settings_file)
    
    # ==================== CONTEXT BUILDING ====================
    
    def build_context_for_prompt(self):
        """
        Build context string to include in system prompt.
        Respects token limits to avoid context overflow.
        """
        context_parts = []
        estimated_tokens = 0
        
        # Add memories (prioritize these)
        memories = self.get_memories()
        if memories:
            memory_text = "User has told me to remember:\n"
            for m in memories[-20:]:  # Last 20 memories max
                memory_text += f"- {m['text']}\n"
            
            tokens_estimate = len(memory_text) // 4
            if estimated_tokens + tokens_estimate < self.max_context_tokens:
                context_parts.append(memory_text)
                estimated_tokens += tokens_estimate
        
        # Add personality if custom
        personality = self.get_setting('personality')
        if personality:
            personality_text = f"\nCustom personality: {personality}\n"
            tokens_estimate = len(personality_text) // 4
            if estimated_tokens + tokens_estimate < self.max_context_tokens:
                context_parts.append(personality_text)
                estimated_tokens += tokens_estimate
        
        # Add response style
        style = self.get_setting('response_style', 'balanced')
        style_instructions = {
            'brief': "\nResponse style: Be extremely concise. 1-3 sentences max.",
            'balanced': "\nResponse style: Be concise but thorough. Under 300 words.",
            'detailed': "\nResponse style: Be comprehensive. Include details and examples."
        }
        if style in style_instructions:
            context_parts.append(style_instructions[style])
        
        return "\n".join(context_parts)
    
    # ==================== STATISTICS ====================
    
    def get_stats(self):
        """Get memory statistics"""
        memories = self.get_memories()
        history = self.get_history()
        settings = self.get_all_settings()
        
        return {
            'memories_count': len(memories),
            'history_count': len(history),
            'settings': settings,
            'memory_directory': str(self.memory_dir)
        }
    
    # ==================== EXPORT/IMPORT ====================
    
    def export_all(self, filepath=None):
        """Export all memory data to a single file"""
        if filepath is None:
            filepath = self.memory_dir / f"backup_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
        
        all_data = {
            'memories': self._load_file(self.memories_file),
            'preferences': self._load_file(self.preferences_file),
            'history': self._load_file(self.history_file),
            'settings': self._load_file(self.settings_file),
            'exported_at': datetime.now().isoformat()
        }
        
        with open(filepath, 'w') as f:
            json.dump(all_data, f, indent=2)
        
        return str(filepath)
    
    def import_all(self, filepath):
        """Import memory data from backup file"""
        with open(filepath, 'r') as f:
            all_data = json.load(f)
        
        if 'memories' in all_data:
            self._save_file(self.memories_file, all_data['memories'])
        if 'preferences' in all_data:
            self._save_file(self.preferences_file, all_data['preferences'])
        if 'history' in all_data:
            self._save_file(self.history_file, all_data['history'])
        if 'settings' in all_data:
            self._save_file(self.settings_file, all_data['settings'])
        
        return True
    
    # ==================== INTERNAL HELPERS ====================
    
    def _load_file(self, filepath):
        """Load JSON file or return empty dict"""
        if filepath.exists():
            try:
                with open(filepath, 'r') as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                return {}
        return {}
    
    def _save_file(self, filepath, data):
        """Save data to JSON file"""
        with open(filepath, 'w') as f:
            json.dump(data, f, indent=2)


# Test if run directly
if __name__ == "__main__":
    # Quick test
    test_config = {'memory': {'directory': '/tmp/test_memory'}}
    mem = MemoryManager(test_config)
    
    mem.remember("I am a freelance data analyst")
    mem.remember("I prefer short responses")
    mem.set_setting('personality', 'Be helpful and concise')
    mem.set_setting('response_style', 'brief')
    
    print("Memories:", mem.get_memories())
    print("Stats:", mem.get_stats())
    print("Context:", mem.build_context_for_prompt())
