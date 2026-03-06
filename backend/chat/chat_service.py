"""
Chat Service Module
Main orchestrator for chat functionality.
Combines session management, AI processing, and response generation.
"""

from typing import Dict, Any, Optional, List

from src.utils.chatbot_utils import BuildChatbot
from src.utils.logger import logging

from backend.chat.session_manager import get_session_manager, ChatSession
from backend.ai.ticket_classifier import classify_ticket
from backend.ai.urgency_detector import detect_urgency
from backend.ai.response_generator import get_response_generator
from backend.storage.csv_database import get_database


class ChatService:
    """
    Main chat service orchestrator.
    Handles the complete chat flow from user input to structured response.
    """
    
    def __init__(self):
        """Initialize the chat service."""
        self.session_manager = get_session_manager()
        self.db = get_database()
        self._response_generator = None  # Lazy load
        self._legacy_chatbot = None  # Lazy load for legacy mode
        
        logging.info("ChatService initialized")
    
    @property
    def response_generator(self):
        """Lazy load response generator."""
        if self._response_generator is None:
            self._response_generator = get_response_generator()
        return self._response_generator
    
    @property
    def legacy_chatbot(self):
        """Lazy load legacy chatbot for backward compatibility."""
        if self._legacy_chatbot is None:
            utils = BuildChatbot()
            self._legacy_chatbot = utils.initialize_chatbot()
        return self._legacy_chatbot
    
    def process_message(self, user_id: str, message: str, 
                        session_id: str = None, 
                        use_structured_response: bool = True) -> Dict[str, Any]:
        """
        Process a user message and generate a response.
        
        This is the main entry point for chat functionality.
        
        Args:
            user_id: The user's ID
            message: The user's message
            session_id: Optional session ID (creates new if not provided)
            use_structured_response: Use new structured response vs legacy
            
        Returns:
            Structured response dict
        """
        try:
            logging.info(f"Processing message from user {user_id}: {message[:100]}...")
            
            # Get or create session
            session = self.session_manager.get_or_create_session(user_id, session_id)
            
            # Save user message
            self.session_manager.add_message(
                session_id=session.session_id,
                role="user",
                content=message
            )
            
            if use_structured_response:
                # Use new AI pipeline
                response = self._process_structured(session, message)
            else:
                # Use legacy chatbot
                response = self._process_legacy(session, message)
            
            # Save assistant response
            self.session_manager.add_message(
                session_id=session.session_id,
                role="assistant",
                content=response.get("draft_reply", response.get("response", "")),
                category=response.get("category"),
                urgency=response.get("urgency"),
                confidence=response.get("confidence")
            )
            
            # Add session info to response
            response["session_id"] = session.session_id
            
            return response
            
        except Exception as e:
            logging.error(f"Error processing message: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "response": "I apologize, but I encountered an error. Please try again.",
                "category": "Other",
                "urgency": "LOW",
                "confidence": "Low"
            }
    
    def _process_structured(self, session: ChatSession, message: str) -> Dict[str, Any]:
        """
        Process message using the structured AI pipeline.

        Ticket creation is deterministic:
        - Detect ticket intent BEFORE calling the LLM so a ticket is always created
          when requested, even if the AI step experiences an error.
        """
        # ── 1. Detect ticket intent early (regex, no LLM) ──────────────────────
        explicit_ticket_request = self.response_generator._detect_ticket_request(message)

        # ── 2. Generate AI response ─────────────────────────────────────────────
        response = self.response_generator.generate_response(
            ticket_text=message,
            session_id=session.session_id
        )

        # Propagate early detection result (overrides LLM-side detection)
        response["explicit_ticket_request"] = explicit_ticket_request

        # ── 3. Ticket creation logic ────────────────────────────────────────────
        # Explicit requests always create a ticket (deterministic).
        # High-urgency messages also create one automatically.
        # Medium-urgency only creates when flagged for immediate attention.
        should_create_ticket = (
            explicit_ticket_request or
            response.get("urgency") == "HIGH" or
            (response.get("urgency") == "MEDIUM" and
             response.get("ticket_analysis", {}).get("requires_immediate_attention", False))
        )

        if should_create_ticket:
            ticket_id = self._create_ticket_if_needed(session, message, response)
            if ticket_id:
                routing = response.get("routing", "Support Team")
                response["ticket_created"] = True
                response["ticket_id"] = ticket_id
                response["status"] = "OPEN"

                if explicit_ticket_request:
                    # Return the clean confirmation message the spec requires
                    response["draft_reply"] = (
                        f"Support ticket created successfully. Our {routing} will "
                        f"prioritize and resolve it.\n\n"
                        f"**Ticket ID:** {ticket_id}"
                    )
                    response["message"] = (
                        "Support ticket created successfully. "
                        "Our AI assistant will prioritize and resolve it."
                    )

        return response
    
    def _process_legacy(self, session: ChatSession, message: str) -> Dict[str, Any]:
        """
        Process message using the legacy chatbot.
        Maintains backward compatibility.
        
        Args:
            session: The chat session
            message: User's message
            
        Returns:
            Response dict compatible with new format
        """
        try:
            config = {"configurable": {"session_id": session.session_id}}
            
            result = self.legacy_chatbot.invoke(
                {"input": message},
                config=config
            )
            
            answer = result.get("answer", result.get("response", ""))
            
            # Add basic classification for consistency
            classification = classify_ticket(message)
            urgency = detect_urgency(message)
            
            return {
                "success": True,
                "response": answer,
                "draft_reply": answer,
                "category": classification["category"],
                "urgency": urgency["urgency"],
                "confidence": "Medium",
                "routing": classification["routing"],
                "legacy_mode": True
            }
            
        except Exception as e:
            logging.error(f"Legacy chatbot error: {str(e)}")
            raise
    
    def _create_ticket_if_needed(self, session: ChatSession, message: str, 
                                  response: Dict) -> Optional[str]:
        """
        Create a support ticket for high/medium urgency issues.
        
        Args:
            session: The chat session
            message: User's message
            response: The generated response
            
        Returns:
            Ticket ID if created
        """
        try:
            ticket_result = self.db.create_ticket(
                user_id=session.user_id,
                session_id=session.session_id,
                category=response.get("category", "Other"),
                urgency=response.get("urgency", "MEDIUM"),
                summary=response.get("summary", message[:200]),
                assigned_team=response.get("routing", "General Support"),
                message=message
            )
            
            if ticket_result["success"]:
                ticket_id = ticket_result["ticket_id"]
                logging.info(f"Created ticket: {ticket_id}")
                return ticket_id
                
        except Exception as e:
            logging.error(f"Error creating ticket: {str(e)}")
        
        return None
    
    def get_chat_history(self, user_id: str, session_id: str = None, 
                         limit: int = 50) -> List[Dict]:
        """
        Get chat history for a user.
        
        Args:
            user_id: The user's ID
            session_id: Optional specific session ID
            limit: Maximum messages to return
            
        Returns:
            List of message dicts
        """
        if session_id:
            return self.session_manager.get_session_history(session_id, limit)
        
        # Get all messages from user's sessions
        sessions = self.session_manager.get_user_sessions(user_id)
        all_messages = []
        
        for session in sessions:
            messages = self.session_manager.get_session_history(session.session_id, limit)
            for msg in messages:
                msg["session_id"] = session.session_id
            all_messages.extend(messages)
        
        # Sort by timestamp and limit
        all_messages.sort(key=lambda x: x.get("timestamp", ""))
        return all_messages[-limit:]
    
    def get_user_sessions(self, user_id: str) -> List[Dict]:
        """
        Get all sessions for a user.
        
        Args:
            user_id: The user's ID
            
        Returns:
            List of session info dicts
        """
        sessions = self.session_manager.get_user_sessions(user_id)
        return [
            {
                "session_id": s.session_id,
                "created_at": s.created_at,
                "is_active": s.is_active,
                "message_count": len(s.messages)
            }
            for s in sessions
        ]
    
    def quick_analyze(self, message: str) -> Dict[str, Any]:
        """
        Quick analysis of a message without full response generation.
        Useful for real-time UI feedback.
        
        Args:
            message: The message to analyze
            
        Returns:
            Quick analysis results
        """
        classification = classify_ticket(message)
        urgency = detect_urgency(message)
        
        return {
            "success": True,
            "category": classification["category"],
            "urgency": urgency["urgency"],
            "routing": classification["routing"],
            "classification_confidence": classification["confidence"],
            "urgency_score": urgency.get("score", 0),
            "requires_immediate_attention": urgency.get("requires_immediate_attention", False)
        }


# Singleton instance
_chat_service = None

def get_chat_service() -> ChatService:
    """Get or create the ChatService singleton."""
    global _chat_service
    if _chat_service is None:
        _chat_service = ChatService()
    return _chat_service
