#!/usr/bin/env python3
"""
Claude API Connector - Handles communication with Anthropic's Claude API
"""

import os


class ClaudeConnector:
    def __init__(self, config):
        """
        Initialize Claude API connector
        
        Args:
            config: Configuration dictionary
        """
        claude_config = config.get('claude', {})
        
        self.api_key = os.environ.get('ANTHROPIC_API_KEY')
        if not self.api_key:
            raise ValueError(
                "ANTHROPIC_API_KEY environment variable not set.\n\n"
                "To set it:\n"
                "1. Get your API key from: https://console.anthropic.com/settings/keys\n"
                "2. Add to your shell profile (~/.zshrc or ~/.bash_profile):\n"
                "   export ANTHROPIC_API_KEY='your-key-here'\n"
                "3. Run: source ~/.zshrc\n"
                "4. Restart this script"
            )
        
        self.model = claude_config.get('model', 'claude-sonnet-4-20250514')
        self.max_tokens = claude_config.get('max_response_tokens', 1024)
        
        # Import here to give better error if not installed
        try:
            from anthropic import Anthropic
            self.client = Anthropic(api_key=self.api_key)
        except ImportError:
            raise ImportError(
                "anthropic package not installed.\n"
                "Run: pip3 install anthropic"
            )
        
        # Track usage for cost estimation
        self.session_input_tokens = 0
        self.session_output_tokens = 0
    
    def send_message(self, message, system_prompt=None, conversation_history=None):
        """
        Send a message to Claude and get response.
        
        Args:
            message: User message text
            system_prompt: System prompt for Claude's behavior
            conversation_history: List of previous messages [{role, content}, ...]
            
        Returns:
            Response text from Claude
        """
        # Build messages list
        messages = []
        
        # Add conversation history if provided
        if conversation_history:
            messages.extend(conversation_history)
        
        # Add current message
        messages.append({
            "role": "user",
            "content": message
        })
        
        try:
            # Make API call
            kwargs = {
                "model": self.model,
                "max_tokens": self.max_tokens,
                "messages": messages
            }
            
            if system_prompt:
                kwargs["system"] = system_prompt
            
            response = self.client.messages.create(**kwargs)
            
            # Track usage
            if hasattr(response, 'usage'):
                self.session_input_tokens += response.usage.input_tokens
                self.session_output_tokens += response.usage.output_tokens
            
            # Extract text response
            response_text = response.content[0].text
            
            return response_text
            
        except Exception as e:
            error_msg = str(e)
            
            # Provide helpful error messages
            if "invalid_api_key" in error_msg.lower():
                return "❌ Invalid API key. Please check your ANTHROPIC_API_KEY."
            elif "rate_limit" in error_msg.lower():
                return "❌ Rate limit exceeded. Please wait a moment and try again."
            elif "context_length" in error_msg.lower() or "too many tokens" in error_msg.lower():
                return "❌ Message too long. Try /clear to reset conversation, or send a shorter message."
            else:
                return f"❌ API Error: {error_msg}"
    
    def estimate_session_cost(self):
        """
        Estimate the cost of this session based on token usage.
        Prices as of early 2025 (may change).
        """
        # Approximate pricing (check Anthropic's current pricing)
        # These are estimates and may not be current
        pricing = {
            'claude-sonnet-4-20250514': {'input': 0.003, 'output': 0.015},  # per 1K tokens
            'claude-opus-4-5-20251101': {'input': 0.015, 'output': 0.075},
            'claude-haiku-4-5-20251001': {'input': 0.00025, 'output': 0.00125},
        }
        
        model_pricing = pricing.get(self.model, pricing['claude-sonnet-4-20250514'])
        
        input_cost = (self.session_input_tokens / 1000) * model_pricing['input']
        output_cost = (self.session_output_tokens / 1000) * model_pricing['output']
        total_cost = input_cost + output_cost
        
        return {
            'input_tokens': self.session_input_tokens,
            'output_tokens': self.session_output_tokens,
            'estimated_cost_usd': round(total_cost, 4),
            'model': self.model
        }
    
    def reset_usage_tracking(self):
        """Reset session usage counters"""
        self.session_input_tokens = 0
        self.session_output_tokens = 0
    
    def get_model_name(self):
        """Get human-readable model name"""
        model_names = {
            'claude-sonnet-4-20250514': 'Claude Sonnet 4',
            'claude-opus-4-5-20251101': 'Claude Opus 4.5',
            'claude-haiku-4-5-20251001': 'Claude Haiku 4.5',
        }
        return model_names.get(self.model, self.model)


# Test if run directly
if __name__ == "__main__":
    config = {
        'claude': {
            'model': 'claude-sonnet-4-20250514',
            'max_response_tokens': 256
        }
    }
    
    try:
        connector = ClaudeConnector(config)
        print(f"✅ Connected to {connector.get_model_name()}")
        
        response = connector.send_message(
            "Say 'Hello! I am working.' and nothing else.",
            system_prompt="You are a test assistant. Be very brief."
        )
        print(f"Response: {response}")
        print(f"Usage: {connector.estimate_session_cost()}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
