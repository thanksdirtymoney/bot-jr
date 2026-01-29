#!/usr/bin/env python3
"""
Gemini API Connector - Handles communication with Google's Gemini API
Free tier available with generous limits (1,500 requests/day)
"""

import os


class GeminiConnector:
    def __init__(self, config):
        """
        Initialize Gemini API connector
        
        Args:
            config: Configuration dictionary
        """
        gemini_config = config.get('gemini', {})
        
        self.api_key = os.environ.get('GOOGLE_API_KEY')
        if not self.api_key:
            raise ValueError(
                "GOOGLE_API_KEY environment variable not set.\n\n"
                "To get a FREE API key:\n"
                "1. Go to: https://makersuite.google.com/app/apikey\n"
                "2. Click 'Create API Key'\n"
                "3. Copy the key\n"
                "4. Add to your shell profile (~/.zshrc or ~/.bash_profile):\n"
                "   export GOOGLE_API_KEY='your-key-here'\n"
                "5. Run: source ~/.zshrc\n"
                "6. Restart this script\n\n"
                "Note: Gemini has a FREE tier with 1,500 requests/day!"
            )
        
        self.model = gemini_config.get('model', 'gemini-1.5-flash')
        self.max_tokens = gemini_config.get('max_response_tokens', 1024)
        
        # Import and initialize
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            self.genai = genai
            self.model_instance = genai.GenerativeModel(self.model)
        except ImportError:
            raise ImportError(
                "google-generativeai package not installed.\n"
                "Run: pip3 install google-generativeai"
            )
        
        # Track usage for estimates
        self.session_input_tokens = 0
        self.session_output_tokens = 0
        self.session_requests = 0
    
    def send_message(self, message, system_prompt=None, conversation_history=None):
        """
        Send a message to Gemini and get response.
        
        Args:
            message: User message text
            system_prompt: System prompt for behavior (prepended to first message)
            conversation_history: List of previous messages [{role, content}, ...]
            
        Returns:
            Response text from Gemini
        """
        try:
            # Build the conversation for Gemini
            # Gemini uses a different format than Claude
            
            # Start a chat if we have history
            chat = self.model_instance.start_chat(history=[])
            
            # Add system prompt context
            full_message = message
            if system_prompt and not conversation_history:
                # Prepend system prompt to first message
                full_message = f"[Context: {system_prompt}]\n\nUser message: {message}"
            
            # If we have history, replay it
            if conversation_history:
                for msg in conversation_history:
                    role = msg.get('role')
                    content = msg.get('content', '')
                    
                    if role == 'user':
                        # Send user message and get response (we'll ignore the responses)
                        # Actually, Gemini's chat history works differently
                        # We need to build the history properly
                        pass
                
                # For simplicity, include recent context in the message
                if conversation_history:
                    context_msgs = conversation_history[-6:]  # Last 3 exchanges
                    context_text = "\n".join([
                        f"{'User' if m['role']=='user' else 'Assistant'}: {m['content'][:200]}"
                        for m in context_msgs
                    ])
                    full_message = f"Recent conversation:\n{context_text}\n\nNew message: {message}"
            
            # Generate response
            generation_config = {
                'max_output_tokens': self.max_tokens,
                'temperature': 0.7,
            }
            
            response = self.model_instance.generate_content(
                full_message,
                generation_config=generation_config
            )
            
            # Track usage
            self.session_requests += 1
            # Gemini doesn't always provide token counts, estimate
            self.session_input_tokens += len(full_message) // 4
            
            # Extract response text
            if response.text:
                self.session_output_tokens += len(response.text) // 4
                return response.text
            else:
                # Check for blocked content
                if response.prompt_feedback:
                    return f"⚠️ Message was filtered: {response.prompt_feedback}"
                return "❌ No response generated"
            
        except Exception as e:
            error_msg = str(e)
            
            if "quota" in error_msg.lower():
                return "❌ Daily quota exceeded. Free tier allows 1,500 requests/day. Try again tomorrow or upgrade."
            elif "api_key" in error_msg.lower():
                return "❌ Invalid API key. Please check your GOOGLE_API_KEY."
            elif "blocked" in error_msg.lower() or "safety" in error_msg.lower():
                return "⚠️ Message was filtered by Gemini's safety settings. Try rephrasing."
            else:
                return f"❌ Gemini Error: {error_msg}"
    
    def estimate_session_cost(self):
        """
        Estimate the cost of this session.
        Gemini has a free tier, so this is mostly informational.
        """
        # Gemini free tier: 1,500 requests/day
        # Paid tier pricing varies
        
        return {
            'input_tokens': self.session_input_tokens,
            'output_tokens': self.session_output_tokens,
            'requests': self.session_requests,
            'estimated_cost_usd': 0.00,  # Free tier!
            'model': self.model,
            'note': 'Gemini free tier: 1,500 requests/day'
        }
    
    def reset_usage_tracking(self):
        """Reset session usage counters"""
        self.session_input_tokens = 0
        self.session_output_tokens = 0
        self.session_requests = 0
    
    def get_model_name(self):
        """Get human-readable model name"""
        model_names = {
            'gemini-1.5-flash': 'Gemini 1.5 Flash (Fast)',
            'gemini-1.5-pro': 'Gemini 1.5 Pro (Advanced)',
            'gemini-pro': 'Gemini Pro',
        }
        return model_names.get(self.model, self.model)


# Test if run directly
if __name__ == "__main__":
    config = {
        'gemini': {
            'model': 'gemini-1.5-flash',
            'max_response_tokens': 256
        }
    }
    
    try:
        connector = GeminiConnector(config)
        print(f"✅ Connected to {connector.get_model_name()}")
        
        response = connector.send_message(
            "Say 'Hello! I am working.' and nothing else.",
            system_prompt="You are a test assistant. Be very brief."
        )
        print(f"Response: {response}")
        print(f"Usage: {connector.estimate_session_cost()}")
        
    except Exception as e:
        print(f"❌ Error: {e}")
