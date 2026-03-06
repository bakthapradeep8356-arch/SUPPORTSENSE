"""
Session Manager Module
Manages chat sessions with message history for conversation continuity.
"""

import os
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass, field

from langchain_core.chat_history import BaseChatMessageHistory, InMemoryChatMessageHistory
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage

from backend.storage.csv_database import get_database
from src.utils.logger import logging


@dataclass
class ChatSession:
    """Represents an active chat session."""
    session_id: str
    user_id: str
    created_at: str
    messages: List[Dict] = field(default_factory=list)
    is_active: bool = True
    
    def add_message(self, role: str, content: str, metadata: Dict = None):
        """Add a message to the session."""
        self.messages.append({
            "role": role,
            "content": content,
            "timestamp": datetime.now().isoformat(),
            "metadata": metadata or {}
        })
    
    def get_history(self, limit: int = 20) -> List[Dict]:
        """Get recent message history."""
        return self.messages[-limit:]
    
    def to_langchain_history(self) -> BaseChatMessageHistory:
        """Convert to LangChain chat history format."""
        history = InMemoryChatMessageHistory()
        for msg in self.messages:
            if msg["role"] == "user":
                history.add_message(HumanMessage(content=msg["content"]))
            elif msg["role"] == "assistant":
                history.add_message(AIMessage(content=msg["content"]))
        return history


class SessionManager:
    """
    Manages chat sessions for multiple users.
    Handles session creation, retrieval, and message history.
    """
    
    def __init__(self):
        """Initialize the session manager."""
        self.db = get_database()
        # In-memory session cache for fast access
        self._sessions: Dict[str, ChatSession] = {}
        logging.info("SessionManager initialized")
    
    def create_session(self, user_id: str) -> ChatSession:
        """
        Create a new chat session for a user.
        
        Args:
            user_id: The user's ID
            
        Returns:
            New ChatSession instance
        """
        # Create session in database
        result = self.db.create_session(user_id)
        
        if not result["success"]:
            raise Exception("Failed to create session")
        
        session_id = result["session_id"]
        
        # Create in-memory session
        session = ChatSession(
            session_id=session_id,
            user_id=user_id,
            created_at=result["created_at"]
        )
        
        # Cache session
        self._sessions[session_id] = session
        
        logging.info(f"Created new session: {session_id} for user: {user_id}")
        return session
    
    def get_session(self, session_id: str) -> Optional[ChatSession]:
        """
        Get an existing session by ID.
        
        Args:
            session_id: The session ID
            
        Returns:
            ChatSession if found, None otherwise
        """
        # Check cache first
        if session_id in self._sessions:
            return self._sessions[session_id]
        
        # Load from database
        # Note: For full production, we'd load messages from DB here
        return None
    
    def get_or_create_session(self, user_id: str, session_id: str = None) -> ChatSession:
        """
        Get existing session or create a new one.
        
        Args:
            user_id: The user's ID
            session_id: Optional specific session ID
            
        Returns:
            ChatSession instance
        """
        if session_id:
            session = self.get_session(session_id)
            if session:
                if session.user_id != user_id:
                    logging.warning(
                        f"Session ownership mismatch: session {session_id} belongs to {session.user_id}, "
                        f"requested by {user_id}. Creating a new session."
                    )
                else:
                    return session
        
        # Get active sessions for user
        user_sessions = self.get_user_sessions(user_id, active_only=True)
        if user_sessions:
            # Return most recent active session
            latest = max(user_sessions, key=lambda s: s.created_at)
            if latest.session_id in self._sessions:
                return self._sessions[latest.session_id]
        
        # Create new session
        return self.create_session(user_id)
    
    def get_user_sessions(self, user_id: str, active_only: bool = True) -> List[ChatSession]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: The user's ID
            active_only: Only return active sessions
            
        Returns:
            List of ChatSession objects
        """
        sessions = self.db.get_user_sessions(user_id, active_only)
        result = []
        
        for s in sessions:
            session_id = s["session_id"]
            if session_id in self._sessions:
                result.append(self._sessions[session_id])
            else:
                # Create ChatSession from DB data
                session = ChatSession(
                    session_id=session_id,
                    user_id=s["user_id"],
                    created_at=s["created_at"],
                    is_active=s.get("is_active", True)
                )
                self._sessions[session_id] = session
                result.append(session)
        
        return result
    
    def add_message(self, session_id: str, role: str, content: str,
                    category: str = None, urgency: str = None, 
                    confidence: str = None) -> bool:
        """
        Add a message to a session.
        
        Args:
            session_id: The session ID
            role: Message role ('user' or 'assistant')
            content: Message content
            category: Optional ticket category (for assistant messages)
            urgency: Optional urgency level
            confidence: Optional confidence level
            
        Returns:
            True if successful
        """
        session = self.get_session(session_id)
        if not session:
            logging.warning(f"Session not found: {session_id}")
            return False
        
        # Add to in-memory session
        session.add_message(role, content, {
            "category": category,
            "urgency": urgency,
            "confidence": confidence
        })
        
        # Persist to database
        self.db.save_message(
            session_id=session_id,
            user_id=session.user_id,
            role=role,
            content=content,
            category=category,
            urgency=urgency,
            confidence=confidence
        )
        
        return True
    
    def get_session_history(self, session_id: str, limit: int = 20) -> List[Dict]:
        """
        Get message history for a session.
        
        Args:
            session_id: The session ID
            limit: Maximum number of messages
            
        Returns:
            List of message dicts
        """
        session = self.get_session(session_id)
        if session:
            return session.get_history(limit)
        
        # Fall back to database
        return self.db.get_session_messages(session_id, limit)
    
    def get_langchain_history(self, session_id: str) -> BaseChatMessageHistory:
        """
        Get session history in LangChain format.
        
        Args:
            session_id: The session ID
            
        Returns:
            LangChain BaseChatMessageHistory
        """
        session = self.get_session(session_id)
        if session:
            return session.to_langchain_history()
        
        return InMemoryChatMessageHistory()
    
    def close_session(self, session_id: str) -> bool:
        """
        Close/deactivate a session.
        
        Args:
            session_id: The session ID
            
        Returns:
            True if successful
        """
        if session_id in self._sessions:
            self._sessions[session_id].is_active = False
        
        # Update in database
        # (Would need to add this method to CSVDatabase)
        logging.info(f"Session closed: {session_id}")
        return True


# Singleton instance
_session_manager = None

def get_session_manager() -> SessionManager:
    """Get or create the SessionManager singleton."""
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
