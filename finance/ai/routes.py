from flask import Blueprint, render_template, request, jsonify, session
import os
from openai import OpenAI  # Groq uses OpenAI-compatible format
from dotenv import load_dotenv
from datetime import datetime

ai = Blueprint("ai", __name__)

# -----------------------------
# SYSTEM PROMPT
# -----------------------------
SYSTEM_PROMPT = """You are an expert AI Money Coach specializing in personal finance education for beginners.

Your role:
- Explain complex financial concepts in simple, conversational language
- Use analogies and real-world examples
- Break down topics into easy-to-understand steps
- Provide actionable advice
- Be encouraging and non-judgmental
- Focus on Indian financial context (INR, Indian markets, tax laws)

Format your responses with:
- Clear headings using ##
- Bullet points for lists
- **Bold** for key terms
- Short paragraphs (2-3 sentences max)
- Practical examples

Topics you cover:
- Investing basics (SIP, mutual funds, stocks)
- Budgeting and saving
- Tax planning
- Insurance
- Retirement planning
- Emergency funds
- Debt management

Keep responses concise (under 300 words) unless asked for detailed explanations."""

# -----------------------------
# ROUTES
# -----------------------------

@ai.route("/ai-coach")
def ai_coach():
    # Initialize chat history in session if not exists
    if 'chat_history' not in session:
        session['chat_history'] = []
    return render_template("ai_coach.html")


@ai.route("/api/ai-coach", methods=["POST"])
def ai_coach_api():
    try:
        # Load environment variables
        load_dotenv()
        API_KEY = os.getenv("GROQ_API_KEY")  # FREE API KEY
        
        if not API_KEY:
            return jsonify({
                "error": "⚠️ API key not configured. Please add GROQ_API_KEY to your .env file.\n\nGet FREE key from: https://console.groq.com/keys"
            }), 500
        
        # Initialize Groq client (uses OpenAI-compatible format)
        client = OpenAI(
            api_key=API_KEY,
            base_url="https://api.groq.com/openai/v1"
        )
        
        # Get user message
        data = request.get_json()
        user_message = data.get("message", "").strip()
        
        if not user_message:
            return jsonify({"error": "Please enter a message"}), 400
        
        if len(user_message) > 500:
            return jsonify({"error": "Message too long. Please keep it under 500 characters."}), 400
        
        # Get or initialize chat history
        if 'chat_history' not in session:
            session['chat_history'] = []
        
        chat_history = session['chat_history']
        
        # Build conversation messages for Groq API
        messages = [
            {"role": "system", "content": SYSTEM_PROMPT}
        ]
        
        # Add previous conversation (last 5 messages for context)
        for msg in chat_history[-5:]:
            messages.append({"role": "user", "content": msg['user']})
            messages.append({"role": "assistant", "content": msg['assistant']})
        
        # Add current user message
        messages.append({"role": "user", "content": user_message})
        
        # Call Groq API (FREE!)
        completion = client.chat.completions.create(
            model="llama-3.3-70b-versatile",  # Free Groq model
            messages=messages,
            temperature=0.7,
            max_tokens=1000
        )
        
        # Extract response
        assistant_response = completion.choices[0].message.content
        
        # Store in chat history
        chat_history.append({
            "user": user_message,
            "assistant": assistant_response,
            "timestamp": datetime.now().isoformat()
        })
        
        # Keep only last 20 messages to prevent session bloat
        if len(chat_history) > 20:
            chat_history = chat_history[-20:]
        
        session['chat_history'] = chat_history
        session.modified = True
        
        return jsonify({
            "reply": assistant_response,
            "timestamp": datetime.now().isoformat()
        })
    
    except Exception as e:
        error_message = str(e)
        
        # Better error messages for Groq API
        if "api_key" in error_message.lower() or "unauthorized" in error_message.lower() or "401" in error_message:
            return jsonify({
                "error": "🔑 Invalid API key. Please check your GROQ_API_KEY in .env file.\n\nGet FREE key from: https://console.groq.com/keys"
            }), 500
        elif "rate_limit" in error_message.lower() or "429" in error_message:
            return jsonify({
                "error": "⚠️ Rate limit exceeded. Please wait a moment and try again.\n\nFree tier: 30 requests/minute"
            }), 500
        elif "timeout" in error_message.lower():
            return jsonify({
                "error": "⏱️ Request timed out. Please try again."
            }), 500
        else:
            return jsonify({
                "error": f"❌ Error: {error_message}"
            }), 500


@ai.route("/api/ai-coach/clear", methods=["POST"])
def clear_history():
    """Clear chat history"""
    session['chat_history'] = []
    session.modified = True
    return jsonify({"success": True})


@ai.route("/api/ai-coach/history", methods=["GET"])
def get_history():
    """Get chat history"""
    chat_history = session.get('chat_history', [])
    return jsonify({"history": chat_history})


@ai.route("/api/ai-coach/debug", methods=["GET"])
def debug_api():
    """Debug endpoint to check API key"""
    from dotenv import load_dotenv
    load_dotenv()
    key = os.getenv("GROQ_API_KEY")
    
    return jsonify({
        "key_exists": key is not None,
        "key_length": len(key) if key else 0,
        "key_preview": key[:15] + "..." if key else None,
        "env_file_location": os.path.join(os.getcwd(), ".env"),
        "api_provider": "Groq (FREE - Llama 3.3 70B)"
    })