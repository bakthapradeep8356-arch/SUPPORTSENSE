import json as _json
import math

from flask import Flask, jsonify, request
from flask.json.provider import DefaultJSONProvider
from flask_cors import CORS

from config.settings import APP_DEBUG, APP_HOST, APP_PORT
from backend.api.routes import register_routes
from backend.chat.chat_service import get_chat_service
from src.utils.chatbot_utils import BuildChatbot
from src.utils.logger import logging


def _sanitize_for_json(obj):
    """Recursively replace float NaN/Inf with None."""
    if isinstance(obj, float) and (math.isnan(obj) or math.isinf(obj)):
        return None
    if isinstance(obj, dict):
        return {k: _sanitize_for_json(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_sanitize_for_json(v) for v in obj]
    return obj


class _SafeJSONProvider(DefaultJSONProvider):
    """JSON provider that converts NaN / Infinity to null (valid JSON)."""

    def dumps(self, obj, **kwargs):
        return _json.dumps(_sanitize_for_json(obj), **kwargs)


# initializing flask app
app = Flask(__name__)
app.json_provider_class = _SafeJSONProvider
app.json = _SafeJSONProvider(app)

# Enable CORS for frontend integration
CORS(app, resources={r"/*": {"origins": "*"}})

# Register new API routes (under /api prefix)
register_routes(app)

# setting up the chatbot(retriever) - legacy mode
utils = BuildChatbot()
chatbot = utils.initialize_chatbot()



# health check / status endpoint
@app.route('/')
def home():
    return jsonify({
        "status": "ok", 
        "message": "SupportSense AI – Customer Support Copilot",
        "version": "1.0.0",
        "endpoints": {
            "health": "/api/health",
            "signup": "/api/signup",
            "login": "/api/login",
            "chat": "/api/chat or /chat (legacy)",
            "analyze": "/api/chat/analyze",
            "classify": "/api/classify",
            "urgency": "/api/urgency"
        }
    })


# Legacy chat endpoint - maintained for backward compatibility
@app.route('/chat', methods=["GET", "POST"])
def chat():
    """
    Legacy chat endpoint - maintains backward compatibility.
    For new features, use /api/chat instead.
    """
    data = request.get_json()
    question = data.get('input', '')
    logging.info(f"[Legacy] User Input: {question}")
    
    # Check if structured response is requested
    use_structured = data.get('structured', False)
    
    if use_structured:
        # Use new chat service
        chat_service = get_chat_service()
        response = chat_service.process_message(
            user_id="anonymous",
            message=question,
            use_structured_response=True
        )
        # Add backward compatible 'response' key
        if 'response' not in response:
            response['response'] = response.get('draft_reply', '')
        return jsonify(response)
    
    # Legacy mode - original behavior
    config = {"configurable": {"session_id": "chat_1"}}

    response = chatbot.invoke({"input": question},
                              config=config) 

    logging.info(f"[Legacy] Chatbot Response: {response['answer']}")

    return jsonify({"response": response['answer']})



if __name__ == "__main__":
    app.run(host=APP_HOST, port=APP_PORT, debug=APP_DEBUG)
