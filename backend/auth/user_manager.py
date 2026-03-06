"""
User Manager Module
Handles user authentication, registration, and session management.
"""

import json
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from functools import wraps

from flask import request, jsonify

from config.settings import TOKEN_EXPIRY_HOURS, TOKENS_FILE
from backend.storage.csv_database import get_database


# ── Token persistence ──────────────────────────────────────────────────────────
# Tokens are written to disk so they survive Flask hot-reloads in dev mode.
# A plain JSON file is intentionally kept simple for this lightweight project.

_TOKEN_FILE = TOKENS_FILE


def _load_tokens() -> Dict[str, Dict]:
    """Load persisted tokens from disk."""
    _TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    if _TOKEN_FILE.exists():
        try:
            with open(_TOKEN_FILE, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except Exception:
            pass
    return {}


def _save_tokens(tokens: Dict[str, Dict]) -> None:
    """Persist tokens to disk."""
    try:
        _TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
        with open(_TOKEN_FILE, "w", encoding="utf-8") as fh:
            json.dump(tokens, fh)
    except Exception:
        pass


# In-memory cache — populated from disk on first access
_active_tokens: Dict[str, Dict] = _load_tokens()


def generate_token(user_id: str, username: str, email: str, expiry_hours: int = TOKEN_EXPIRY_HOURS) -> str:
    """
    Generate an authentication token for a user.
    Token is written to disk so it survives Flask hot-reloads.
    """
    token = secrets.token_urlsafe(32)
    expiry = datetime.now() + timedelta(hours=expiry_hours)

    _active_tokens[token] = {
        "user_id": user_id,
        "username": username,
        "email": email,
        "created_at": datetime.now().isoformat(),
        "expires_at": expiry.isoformat()
    }
    _save_tokens(_active_tokens)
    return token


def verify_token(token: str) -> Optional[Dict[str, Any]]:
    """
    Verify and return token data if valid.
    Returns None if token is invalid or expired.
    """
    if token not in _active_tokens:
        return None

    token_data = _active_tokens[token]
    try:
        expiry = datetime.fromisoformat(token_data["expires_at"])
    except (KeyError, ValueError):
        del _active_tokens[token]
        _save_tokens(_active_tokens)
        return None

    if datetime.now() > expiry:
        del _active_tokens[token]
        _save_tokens(_active_tokens)
        return None

    return token_data


def invalidate_token(token: str) -> bool:
    """Invalidate (logout) a token."""
    if token in _active_tokens:
        del _active_tokens[token]
        _save_tokens(_active_tokens)
        return True
    return False


def require_auth(f):
    """
    Decorator to require authentication for an endpoint.
    Expects Authorization header with Bearer token.
    """
    @wraps(f)
    def decorated(*args, **kwargs):
        auth_header = request.headers.get('Authorization', '')
        
        if not auth_header.startswith('Bearer '):
            return jsonify({
                "success": False,
                "error": "Missing or invalid authorization header"
            }), 401
        
        token = auth_header.split(' ', 1)[1]
        token_data = verify_token(token)
        
        if not token_data:
            return jsonify({
                "success": False,
                "error": "Invalid or expired token"
            }), 401
        
        # Add user info to request context
        request.user = token_data
        return f(*args, **kwargs)
    
    return decorated


class UserManager:
    """
    User management service.
    Handles signup, login, logout, and user CRUD operations.
    """
    
    def __init__(self):
        self.db = get_database()
    
    def signup(self, username: str, email: str, password: str) -> Dict[str, Any]:
        """
        Register a new user.
        
        Args:
            username: Unique username
            email: User's email address
            password: Plain text password (will be hashed)
            
        Returns:
            Dict with success status and user data or error message
        """
        # Validate input
        if not username or len(username) < 3:
            return {"success": False, "error": "Username must be at least 3 characters"}
        
        if not email or '@' not in email:
            return {"success": False, "error": "Invalid email address"}
        
        if not password or len(password) < 6:
            return {"success": False, "error": "Password must be at least 6 characters"}
        
        # Create user
        result = self.db.create_user(username, email, password)
        
        if result["success"]:
            # Generate token for immediate login
            user = result["user"]
            token = generate_token(
                user["user_id"], 
                user["username"], 
                user["email"]
            )
            result["token"] = token
        
        return result
    
    def login(self, email: str, password: str) -> Dict[str, Any]:
        """
        Authenticate user and return token.
        
        Args:
            email: User's email address
            password: Plain text password
            
        Returns:
            Dict with success status, user data, and token or error message
        """
        if not email or not password:
            return {"success": False, "error": "Email and password are required"}
        
        result = self.db.authenticate_user(email, password)
        
        if result["success"]:
            user = result["user"]
            token = generate_token(
                user["user_id"],
                user["username"],
                user["email"]
            )
            result["token"] = token
        
        return result
    
    def logout(self, token: str) -> Dict[str, Any]:
        """
        Logout user by invalidating token.
        
        Args:
            token: Authentication token
            
        Returns:
            Dict with success status
        """
        success = invalidate_token(token)
        return {"success": success, "message": "Logged out successfully" if success else "Invalid token"}
    
    def get_user(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by ID (excludes password)."""
        user = self.db.get_user_by_id(user_id)
        if user:
            # Remove sensitive data
            user.pop('password_hash', None)
        return user
    
    def update_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """Update user information."""
        return self.db.update_user(user_id, updates)
    
    def delete_user(self, user_id: str) -> Dict[str, Any]:
        """Delete (deactivate) user."""
        return self.db.delete_user(user_id)
    
    def get_current_user(self) -> Optional[Dict[str, Any]]:
        """Get the currently authenticated user from request context."""
        if hasattr(request, 'user'):
            return self.get_user(request.user["user_id"])
        return None


# Singleton instance
_user_manager = None

def get_user_manager() -> UserManager:
    """Get or create the UserManager singleton instance."""
    global _user_manager
    if _user_manager is None:
        _user_manager = UserManager()
    return _user_manager
