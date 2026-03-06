"""
API Routes Module
Defines all API endpoints for SupportSense AI.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime

from src.utils.logger import logging

from backend.auth.user_manager import (
    get_user_manager, 
    require_auth, 
    verify_token
)
from backend.chat.chat_service import get_chat_service
from backend.ai.ticket_classifier import classify_ticket
from backend.ai.urgency_detector import detect_urgency
from backend.storage.csv_database import get_database


# Create Flask Blueprint
api = Blueprint('api', __name__)


# ====================
# HEALTH CHECK
# ====================

@api.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        "status": "healthy",
        "service": "SupportSense AI",
        "version": "1.0.0",
        "timestamp": datetime.now().isoformat()
    })


# ====================
# AUTHENTICATION ENDPOINTS
# ====================

@api.route('/signup', methods=['POST'])
def signup():
    """
    Register a new user.
    
    Request body:
    {
        "username": "string",
        "email": "string",
        "password": "string"
    }
    
    Returns:
    {
        "success": bool,
        "user": {...},
        "token": "string"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400
        
        username = data.get('username', '').strip()
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not username or not email or not password:
            return jsonify({
                "success": False,
                "error": "Username, email, and password are required"
            }), 400
        
        user_manager = get_user_manager()
        result = user_manager.signup(username, email, password)
        
        if result["success"]:
            logging.info(f"New user registered: {email}")
            return jsonify(result), 201
        else:
            return jsonify(result), 400
            
    except Exception as e:
        logging.error(f"Signup error: {str(e)}")
        return jsonify({
            "success": False,
            "error": "Internal server error"
        }), 500


@api.route('/login', methods=['POST'])
def login():
    """
    Authenticate user and return token.
    
    Request body:
    {
        "email": "string",
        "password": "string"
    }
    
    Returns:
    {
        "success": bool,
        "user": {...},
        "token": "string"
    }
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400
        
        email = data.get('email', '').strip()
        password = data.get('password', '')
        
        if not email or not password:
            return jsonify({
                "success": False,
                "error": "Email and password are required"
            }), 400
        
        user_manager = get_user_manager()
        result = user_manager.login(email, password)
        
        if result["success"]:
            logging.info(f"User logged in: {email}")
            return jsonify(result), 200
        else:
            return jsonify(result), 401
            
    except Exception as e:
        logging.error(f"Login error: {str(e)}")
        return jsonify({
            "success": False,
            "error": "Internal server error"
        }), 500


@api.route('/logout', methods=['POST'])
@require_auth
def logout():
    """
    Logout user and invalidate token.
    
    Requires: Authorization header with Bearer token
    """
    try:
        auth_header = request.headers.get('Authorization', '')
        token = auth_header.split(' ', 1)[1] if ' ' in auth_header else ''
        
        user_manager = get_user_manager()
        result = user_manager.logout(token)
        
        return jsonify(result), 200
        
    except Exception as e:
        logging.error(f"Logout error: {str(e)}")
        return jsonify({
            "success": False,
            "error": "Internal server error"
        }), 500


@api.route('/me', methods=['GET'])
@require_auth
def get_current_user():
    """
    Get current authenticated user info.
    
    Requires: Authorization header with Bearer token
    """
    try:
        user_manager = get_user_manager()
        user = user_manager.get_current_user()
        
        if user:
            return jsonify({
                "success": True,
                "user": user
            }), 200
        else:
            return jsonify({
                "success": False,
                "error": "User not found"
            }), 404
            
    except Exception as e:
        logging.error(f"Get user error: {str(e)}")
        return jsonify({
            "success": False,
            "error": "Internal server error"
        }), 500


# ====================
# CHAT ENDPOINTS
# ====================

@api.route('/chat', methods=['POST'])
def chat():
    """
    Process a chat message and return AI response.
    
    Can be used with or without authentication.
    Authenticated users get session persistence.
    
    Request body:
    {
        "input": "string",
        "session_id": "string" (optional),
        "structured": bool (optional, default true)
    }
    
    Returns structured response with category, urgency, etc.
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400
        
        message = data.get('input', '').strip()
        session_id = data.get('session_id')
        use_structured = data.get('structured', True)
        
        if not message:
            return jsonify({
                "success": False,
                "error": "Message input is required"
            }), 400
        
        # Check for authentication
        auth_header = request.headers.get('Authorization', '')
        user_id = "anonymous"
        
        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1]
            token_data = verify_token(token)
            if not token_data:
                return jsonify({
                    "success": False,
                    "error": "Invalid or expired token. Please log in again."
                }), 401
            user_id = token_data["user_id"]
        
        # Process message
        chat_service = get_chat_service()
        response = chat_service.process_message(
            user_id=user_id,
            message=message,
            session_id=session_id,
            use_structured_response=use_structured
        )
        
        logging.info(f"Chat response generated for user {user_id}")
        
        # For backward compatibility, include 'response' key
        if 'response' not in response and 'draft_reply' in response:
            response['response'] = response['draft_reply']
        
        return jsonify(response), 200
        
    except Exception as e:
        logging.error(f"Chat error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e),
            "response": "I apologize, but I encountered an error. Please try again."
        }), 500


@api.route('/chat/analyze', methods=['POST'])
def analyze_ticket():
    """
    Quick ticket analysis without full response generation.
    
    Request body:
    {
        "input": "string"
    }
    
    Returns category, urgency, and routing info.
    """
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({
                "success": False,
                "error": "Request body is required"
            }), 400
        
        message = data.get('input', '').strip()
        
        if not message:
            return jsonify({
                "success": False,
                "error": "Message input is required"
            }), 400
        
        chat_service = get_chat_service()
        result = chat_service.quick_analyze(message)
        
        return jsonify(result), 200
        
    except Exception as e:
        logging.error(f"Analysis error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@api.route('/chat/history', methods=['GET'])
@require_auth
def get_chat_history():
    """
    Get chat history for authenticated user.
    
    Query params:
    - session_id: Optional specific session
    - limit: Max messages (default 50)
    
    Requires: Authorization header with Bearer token
    """
    try:
        user_id = request.user["user_id"]
        session_id = request.args.get('session_id')
        limit = int(request.args.get('limit', 50))
        
        chat_service = get_chat_service()
        history = chat_service.get_chat_history(user_id, session_id, limit)
        
        return jsonify({
            "success": True,
            "history": history,
            "count": len(history)
        }), 200
        
    except Exception as e:
        logging.error(f"History error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@api.route('/chat/sessions', methods=['GET'])
@require_auth
def get_user_sessions():
    """
    Get all chat sessions for authenticated user.
    
    Requires: Authorization header with Bearer token
    """
    try:
        user_id = request.user["user_id"]
        
        chat_service = get_chat_service()
        sessions = chat_service.get_user_sessions(user_id)
        
        return jsonify({
            "success": True,
            "sessions": sessions,
            "count": len(sessions)
        }), 200
        
    except Exception as e:
        logging.error(f"Sessions error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ====================
# TICKET ENDPOINTS
# ====================

@api.route('/tickets', methods=['GET'])
def get_user_tickets():
    """
    Get tickets for the current user.

    Preferred auth: Authorization header with Bearer token.
    Fallback: query param user_id (used by frontend resilience path).
    """
    try:
        auth_header = request.headers.get('Authorization', '')
        user_id = None

        if auth_header.startswith('Bearer '):
            token = auth_header.split(' ', 1)[1]
            token_data = verify_token(token)
            if token_data:
                user_id = token_data.get("user_id")

        # Fallback path when token is temporarily unavailable/expired in client state.
        if not user_id:
            user_id = (request.args.get("user_id") or "").strip()

        if not user_id:
            return jsonify({
                "success": False,
                "error": "Authentication required"
            }), 401
        
        db = get_database()
        tickets = db.get_user_tickets(user_id)
        
        return jsonify({
            "success": True,
            "tickets": tickets,
            "count": len(tickets)
        }), 200
        
    except Exception as e:
        logging.error(f"Tickets error: {str(e)}")
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


# ====================
# UTILITY ENDPOINTS
# ====================

@api.route('/classify', methods=['POST'])
def classify_endpoint():
    """
    Classify a ticket text.
    
    Request body:
    {
        "text": "string"
    }
    """
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({
                "success": False,
                "error": "Text is required"
            }), 400
        
        result = classify_ticket(text)
        result["success"] = True
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


@api.route('/urgency', methods=['POST'])
def urgency_endpoint():
    """
    Detect urgency level of a ticket.
    
    Request body:
    {
        "text": "string"
    }
    """
    try:
        data = request.get_json()
        text = data.get('text', '').strip()
        
        if not text:
            return jsonify({
                "success": False,
                "error": "Text is required"
            }), 400
        
        result = detect_urgency(text)
        result["success"] = True
        
        return jsonify(result), 200
        
    except Exception as e:
        return jsonify({
            "success": False,
            "error": str(e)
        }), 500


def register_routes(app):
    """
    Register all API routes with the Flask app.
    
    Args:
        app: Flask application instance
    """
    app.register_blueprint(api, url_prefix='/api')
    logging.info("API routes registered successfully")
