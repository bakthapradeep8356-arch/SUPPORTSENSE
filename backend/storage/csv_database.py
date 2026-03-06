"""
CSV Database Module
Handles all CSV-based data storage operations for SupportSense AI.
Supports CRUD operations for users and chat sessions.
"""

import os
import csv
import math
import pandas as pd
from datetime import datetime
from typing import Optional, Dict, List, Any
from pathlib import Path
import hashlib
import secrets


class CSVDatabase:
    """
    CSV-based database handler for lightweight local storage.
    No external database dependencies required.
    """
    
    def __init__(self, data_dir: str = "data"):
        """Initialize CSV database with data directory."""
        self.data_dir = Path(data_dir)
        self.data_dir.mkdir(parents=True, exist_ok=True)
        
        # Define file paths
        self.users_file = self.data_dir / "users.csv"
        self.sessions_file = self.data_dir / "chat_sessions.csv"
        self.messages_file = self.data_dir / "chat_messages.csv"
        self.tickets_file = self.data_dir / "tickets.csv"
        
        # Initialize files if they don't exist
        self._initialize_files()
    
    def _initialize_files(self):
        """Create CSV files with headers if they don't exist."""
        # Users file
        if not self.users_file.exists():
            pd.DataFrame(columns=[
                'user_id', 'username', 'email', 'password_hash', 
                'created_at', 'updated_at', 'is_active'
            ]).to_csv(self.users_file, index=False)
        
        # Chat sessions file
        if not self.sessions_file.exists():
            pd.DataFrame(columns=[
                'session_id', 'user_id', 'created_at', 'last_activity', 'is_active'
            ]).to_csv(self.sessions_file, index=False)
        
        # Chat messages file
        if not self.messages_file.exists():
            pd.DataFrame(columns=[
                'message_id', 'session_id', 'user_id', 'role', 'content',
                'category', 'urgency', 'confidence', 'created_at'
            ]).to_csv(self.messages_file, index=False)
        
        # Tickets file
        if not self.tickets_file.exists():
            pd.DataFrame(columns=[
                'ticket_id', 'user_id', 'message', 'session_id', 'category', 'urgency',
                'summary', 'status', 'assigned_team', 'created_at', 'resolved_at'
            ]).to_csv(self.tickets_file, index=False)
        else:
            # Migrate existing file: add 'message' column if absent
            df = pd.read_csv(self.tickets_file)
            if 'message' not in df.columns:
                df.insert(2, 'message', '')
                df.to_csv(self.tickets_file, index=False)
    
    # ==================== PASSWORD HASHING ====================
    
    @staticmethod
    def hash_password(password: str) -> str:
        """Hash password using SHA-256 with salt."""
        salt = secrets.token_hex(16)
        password_hash = hashlib.sha256((password + salt).encode()).hexdigest()
        return f"{salt}:{password_hash}"
    
    @staticmethod
    def verify_password(password: str, stored_hash: str) -> bool:
        """Verify password against stored hash."""
        try:
            salt, hash_value = stored_hash.split(':')
            test_hash = hashlib.sha256((password + salt).encode()).hexdigest()
            return test_hash == hash_value
        except (ValueError, AttributeError):
            return False
    
    # ==================== USER OPERATIONS ====================
    
    def create_user(self, username: str, email: str, password: str) -> Dict[str, Any]:
        """
        Create a new user.
        Returns user data (without password) or error.
        """
        df = pd.read_csv(self.users_file)
        
        # Check if email already exists
        if email.lower() in df['email'].str.lower().values:
            return {"success": False, "error": "Email already registered"}
        
        # Check if username already exists
        if username.lower() in df['username'].str.lower().values:
            return {"success": False, "error": "Username already taken"}
        
        # Generate user ID
        user_id = f"user_{secrets.token_hex(8)}"
        now = datetime.now().isoformat()
        
        # Create new user record
        new_user = pd.DataFrame([{
            'user_id': user_id,
            'username': username,
            'email': email.lower(),
            'password_hash': self.hash_password(password),
            'created_at': now,
            'updated_at': now,
            'is_active': True
        }])
        
        # Append to file
        df = pd.concat([df, new_user], ignore_index=True)
        df.to_csv(self.users_file, index=False)
        
        return {
            "success": True,
            "user": {
                "user_id": user_id,
                "username": username,
                "email": email.lower(),
                "created_at": now
            }
        }
    
    def get_user_by_email(self, email: str) -> Optional[Dict[str, Any]]:
        """Get user by email address."""
        df = pd.read_csv(self.users_file)
        user_row = df[df['email'].str.lower() == email.lower()]
        
        if user_row.empty:
            return None
        
        return user_row.iloc[0].to_dict()
    
    def get_user_by_id(self, user_id: str) -> Optional[Dict[str, Any]]:
        """Get user by user ID."""
        df = pd.read_csv(self.users_file)
        user_row = df[df['user_id'] == user_id]
        
        if user_row.empty:
            return None
        
        return user_row.iloc[0].to_dict()
    
    def update_user(self, user_id: str, updates: Dict[str, Any]) -> Dict[str, Any]:
        """
        Update user information.
        Allowed fields: username, email, password, is_active
        """
        df = pd.read_csv(self.users_file)
        user_idx = df[df['user_id'] == user_id].index
        
        if len(user_idx) == 0:
            return {"success": False, "error": "User not found"}
        
        idx = user_idx[0]
        
        # Handle password update separately
        if 'password' in updates:
            updates['password_hash'] = self.hash_password(updates.pop('password'))
        
        # Update allowed fields
        allowed_fields = ['username', 'email', 'password_hash', 'is_active']
        for field, value in updates.items():
            if field in allowed_fields:
                df.at[idx, field] = value
        
        df.at[idx, 'updated_at'] = datetime.now().isoformat()
        df.to_csv(self.users_file, index=False)
        
        return {"success": True, "message": "User updated successfully"}
    
    def delete_user(self, user_id: str) -> Dict[str, Any]:
        """Delete (deactivate) a user."""
        df = pd.read_csv(self.users_file)
        user_idx = df[df['user_id'] == user_id].index
        
        if len(user_idx) == 0:
            return {"success": False, "error": "User not found"}
        
        # Soft delete - set is_active to False
        df.at[user_idx[0], 'is_active'] = False
        df.at[user_idx[0], 'updated_at'] = datetime.now().isoformat()
        df.to_csv(self.users_file, index=False)
        
        return {"success": True, "message": "User deactivated successfully"}
    
    def authenticate_user(self, email: str, password: str) -> Dict[str, Any]:
        """
        Authenticate user with email and password.
        Returns user data on success, error on failure.
        """
        user = self.get_user_by_email(email)
        
        if not user:
            return {"success": False, "error": "Invalid email or password"}
        
        if not user.get('is_active', True):
            return {"success": False, "error": "Account is deactivated"}
        
        if not self.verify_password(password, user.get('password_hash', '')):
            return {"success": False, "error": "Invalid email or password"}
        
        return {
            "success": True,
            "user": {
                "user_id": user['user_id'],
                "username": user['username'],
                "email": user['email']
            }
        }
    
    # ==================== SESSION OPERATIONS ====================
    
    def create_session(self, user_id: str) -> Dict[str, Any]:
        """Create a new chat session for user."""
        df = pd.read_csv(self.sessions_file)
        
        session_id = f"session_{secrets.token_hex(8)}"
        now = datetime.now().isoformat()
        
        new_session = pd.DataFrame([{
            'session_id': session_id,
            'user_id': user_id,
            'created_at': now,
            'last_activity': now,
            'is_active': True
        }])
        
        df = pd.concat([df, new_session], ignore_index=True)
        df.to_csv(self.sessions_file, index=False)
        
        return {
            "success": True,
            "session_id": session_id,
            "created_at": now
        }
    
    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[Dict]:
        """Get all sessions for a user."""
        df = pd.read_csv(self.sessions_file)
        sessions = df[df['user_id'] == user_id]
        
        if active_only:
            sessions = sessions[sessions['is_active'] == True]
        
        return sessions.to_dict('records')
    
    def update_session_activity(self, session_id: str):
        """Update session last activity timestamp."""
        df = pd.read_csv(self.sessions_file)
        session_idx = df[df['session_id'] == session_id].index
        
        if len(session_idx) > 0:
            df.at[session_idx[0], 'last_activity'] = datetime.now().isoformat()
            df.to_csv(self.sessions_file, index=False)
    
    # ==================== MESSAGE OPERATIONS ====================
    
    def save_message(self, session_id: str, user_id: str, role: str, 
                     content: str, category: str = None, urgency: str = None,
                     confidence: str = None) -> Dict[str, Any]:
        """Save a chat message."""
        df = pd.read_csv(self.messages_file)
        
        message_id = f"msg_{secrets.token_hex(8)}"
        now = datetime.now().isoformat()
        
        new_message = pd.DataFrame([{
            'message_id': message_id,
            'session_id': session_id,
            'user_id': user_id,
            'role': role,
            'content': content,
            'category': category or '',
            'urgency': urgency or '',
            'confidence': confidence or '',
            'created_at': now
        }])
        
        df = pd.concat([df, new_message], ignore_index=True)
        df.to_csv(self.messages_file, index=False)
        
        # Update session activity
        self.update_session_activity(session_id)
        
        return {"success": True, "message_id": message_id}
    
    def get_session_messages(self, session_id: str, limit: int = 50) -> List[Dict]:
        """Get messages for a session."""
        df = pd.read_csv(self.messages_file)
        messages = df[df['session_id'] == session_id].tail(limit)
        return messages.to_dict('records')
    
    # ==================== TICKET OPERATIONS ====================
    
    def create_ticket(self, user_id: str, session_id: str, category: str,
                      urgency: str, summary: str, assigned_team: str,
                      message: str = "") -> Dict[str, Any]:
        """Create a support ticket and persist it to tickets.csv."""
        df = pd.read_csv(self.tickets_file)

        ticket_id = f"TKT-{datetime.now().strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
        now = datetime.now().isoformat()

        new_ticket = pd.DataFrame([{
            'ticket_id': ticket_id,
            'user_id': user_id,
            'message': message[:500] if message else "",   # store original user message
            'session_id': session_id,
            'category': category,
            'urgency': urgency,
            'summary': summary,
            'status': 'OPEN',
            'assigned_team': assigned_team,
            'created_at': now,
            'resolved_at': ''
        }])

        df = pd.concat([df, new_ticket], ignore_index=True)
        df.to_csv(self.tickets_file, index=False)

        return {"success": True, "ticket_id": ticket_id}
    
    @staticmethod
    def _sanitize_records(records: List[Dict]) -> List[Dict]:
        """Replace float NaN / inf values with None so JSON serialization is valid."""
        for rec in records:
            for key, val in rec.items():
                if isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
                    rec[key] = None
        return records

    def get_user_tickets(self, user_id: str) -> List[Dict]:
        """Get all tickets for a user, sorted newest-first."""
        df = pd.read_csv(self.tickets_file)
        tickets = df[df['user_id'] == user_id].copy()

        records = tickets.to_dict('records')

        # Sanitize NaN/Inf → None at dict level (pandas .where doesn't stick for float cols)
        self._sanitize_records(records)

        # Sort newest first
        records.sort(key=lambda r: r.get('created_at') or '', reverse=True)
        return records


# Singleton instance
_db_instance = None

def get_database() -> CSVDatabase:
    """Get or create the database singleton instance."""
    global _db_instance
    if _db_instance is None:
        _db_instance = CSVDatabase()
    return _db_instance
