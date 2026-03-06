"""
Response Generator Module
Generates professional AI responses using the existing RAG pipeline.
Integrates with the LangChain retrieval chain for knowledge-grounded responses.
INCLUDES STRICT HALLUCINATION PREVENTION MEASURES.
"""

import os
import sys
import re
from typing import Dict, List, Optional, Any
from dataclasses import dataclass

# Import existing chatbot utilities
from src.utils.chatbot_utils import BuildRetrievalchain
from src.utils.logger import logging
from src.utils.exception import Custom_exception

from backend.ai.ticket_classifier import classify_ticket
from backend.ai.urgency_detector import detect_urgency


# Keywords that indicate a dataset record retrieval query
DATASET_QUERY_KEYWORDS = [
    "show", "list", "find", "display", "records", "tickets",
    "entries", "dataset", "all", "get", "fetch", "retrieve"
]


def _is_dataset_query(query: str) -> bool:
    """
    Detect if the user is requesting dataset records.
    Returns True if the query contains keywords like show, list, find, etc.
    """
    query_lower = query.lower()
    for keyword in DATASET_QUERY_KEYWORDS:
        if keyword in query_lower:
            return True
    return False


def format_dataset_records(docs: List[Any]) -> str:
    """
    Format retrieved documents as structured dataset records.
    Returns the exact dataset rows as stored, without summarization.
    """
    if not docs:
        return "I could not find this information in the dataset. Please provide more details."
    
    results = []
    for i, doc in enumerate(docs, 1):
        content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
        results.append(f"Record {i}\n{content.strip()}\n")
    
    return "\n".join(results)


@dataclass
class ResponseConfig:
    """Configuration for response generation."""
    min_confidence_threshold: float = 0.3
    professional_tone: bool = True
    strict_grounding: bool = True  # HALLUCINATION PREVENTION


class ResponseGenerator:
    """
    Generates AI-powered support responses using the existing RAG pipeline.
    Extends the base chatbot with structured output and additional features.
    IMPLEMENTS STRICT GROUNDING TO PREVENT HALLUCINATION.
    """
    
    # Phrases that indicate ticket creation request — keep in sync with chat_service.py
    TICKET_REQUEST_PATTERNS = [
        r"raise\s+(?:a\s+)?ticket",
        r"create\s+(?:a\s+)?ticket",
        r"open\s+(?:a\s+)?ticket",
        r"generate\s+(?:a\s+)?ticket",
        r"file\s+(?:a\s+)?(?:support\s+)?ticket",
        r"submit\s+(?:a\s+)?ticket",
        r"log\s+(?:a\s+)?ticket",
        r"i\s+(?:want|need)\s+(?:to\s+)?(?:raise|create|open|generate)\s+(?:a\s+)?ticket",
        r"(?:please\s+)?escalate\s+(?:this|my|the)?",
        r"speak\s+(?:to|with)\s+(?:a\s+)?(?:human|agent|support\s*(?:team|agent)?)",
        r"connect\s+(?:me\s+)?(?:to|with)\s+(?:a\s+)?(?:human|agent|support)",
    ]
    
    def __init__(self, config: Optional[ResponseConfig] = None):
        """Initialize the response generator with the existing retrieval chain."""
        self.config = config or ResponseConfig()
        self._initialize_retrieval_chain()
        # Compile ticket patterns for efficiency
        self._ticket_patterns = [re.compile(p, re.IGNORECASE) for p in self.TICKET_REQUEST_PATTERNS]
    
    def _initialize_retrieval_chain(self):
        """Initialize the LangChain retrieval components."""
        try:
            logging.info("Initializing ResponseGenerator with existing RAG pipeline...")
            
            # Use existing retrieval chain builder
            self.chain_builder = BuildRetrievalchain()
            
            # Load components
            self.embeddings = self.chain_builder.load_embeddings()
            self.llm = self.chain_builder.load_llm()
            self.vectorstore = self.chain_builder.load_vectorstore(self.embeddings)
            self.retriever = self.chain_builder.create_retriever(self.vectorstore)
            
            logging.info("ResponseGenerator initialized successfully.")
            
        except Exception as e:
            logging.error(f"Error initializing ResponseGenerator: {str(e)}")
            raise Custom_exception(e, sys)
    
    def _detect_ticket_request(self, text: str) -> bool:
        """
        Detect if user is explicitly requesting to create a ticket.
        Returns True if any ticket request pattern matches.
        """
        for pattern in self._ticket_patterns:
            if pattern.search(text):
                return True
        return False
    
    def _generate_summary(self, text: str, category: str) -> str:
        """Generate a brief summary of the ticket."""
        # Simple extractive summary - first sentence or phrase
        sentences = text.replace('?', '.').replace('!', '.').split('.')
        first_sentence = sentences[0].strip() if sentences else text[:100]
        
        # Add category context
        return f"Customer inquiry about {category.lower()}: {first_sentence}"
    
    def _calculate_confidence(self, docs_with_scores: List, urgency_result: Dict) -> str:
        """Calculate response confidence based on retrieval quality and similarity scores."""
        if not docs_with_scores:
            return "Low"

        scores = [float(s) for _, s in docs_with_scores]
        avg_score = sum(scores) / len(scores)
        n = len(docs_with_scores)

        if n >= 3 and avg_score >= 0.80:
            return "High"
        elif n >= 2 or avg_score >= 0.75:
            return "Medium"
        return "Low"
    
    def _retrieve_with_scores(self, query: str, k: int = 5) -> List[tuple]:
        """
        Retrieve documents using the pre-configured retriever (source of truth for
        threshold filtering) then attempt to enrich each doc with a similarity score.

        The retriever already has score_threshold=0.7 and search_type=
        'similarity_score_threshold' set at the Pinecone level, so we trust its
        results directly.  We only use similarity_search_with_score to get numeric
        scores for display; if that call fails or returns a different format we fall
        back to a sensible placeholder so the main response is never blocked.
        """
        # 1. Use the already-configured retriever — this is the primary filter.
        docs = self.retriever.invoke(query)
        if not docs:
            logging.info("Retriever returned 0 documents for query.")
            return []

        logging.info(f"Retriever returned {len(docs)} document(s) for query.")

        # 2. Try to get real similarity scores for the display panel (best-effort).
        try:
            scored = self.vectorstore.similarity_search_with_score(query, k=k)
            # Build a lookup: content prefix -> score
            score_map = {}
            for doc, score in scored:
                content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
                score_map[content[:80]] = float(score)

            results = []
            for doc in docs:
                content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
                key = content[:80]
                raw_score = score_map.get(key, 0.75)
                # Normalise: if the index uses L2 distance the score may be near 0
                # for very similar docs; detect that and invert to a 0-1 range.
                if raw_score < 0.0:
                    raw_score = 0.75
                elif raw_score > 1.0:
                    # Likely an L2 distance — convert to approximate similarity
                    raw_score = max(0.0, 1.0 - raw_score)
                results.append((doc, max(0.70, raw_score)))
            return results

        except Exception as e:
            logging.warning(f"similarity_search_with_score unavailable ({e}); using placeholder scores.")
            return [(doc, 0.75) for doc in docs]

    def _has_relevant_context(self, query: str, docs: List[Any]) -> bool:
        """Heuristic gate to block weak retrieval context from reaching the LLM."""
        if not docs:
            return False

        query_tokens = {
            token for token in re.findall(r"[a-zA-Z0-9]+", query.lower())
            if len(token) >= 3
        }
        if not query_tokens:
            return False

        best_overlap = 0
        for doc in docs:
            content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
            doc_tokens = {
                token for token in re.findall(r"[a-zA-Z0-9]+", content.lower())
                if len(token) >= 3
            }
            overlap = len(query_tokens & doc_tokens)
            if overlap > best_overlap:
                best_overlap = overlap

        # Require at least one meaningful token overlap to treat context as relevant.
        return best_overlap >= 1
    
    def generate_response(self, ticket_text: str, session_id: str = "default") -> Dict[str, Any]:
        """
        Generate a comprehensive structured response for a support ticket.
        
        This method:
        1. Classifies the ticket
        2. Detects urgency
        3. Checks for explicit ticket creation requests
        4. Retrieves relevant knowledge
        5. Generates an AI response WITH STRICT GROUNDING
        6. Returns structured output
        
        HALLUCINATION PREVENTION:
        - Only answers using retrieved context
        - Asks for clarification when information is missing
        - Never fabricates product/order information
        
        Args:
            ticket_text: The customer's support ticket text
            session_id: Session ID for conversation continuity
            
        Returns:
            Structured response with category, urgency, summary, draft_reply, etc.
        """
        try:
            logging.info(f"Processing ticket: {ticket_text[:100]}...")
            
            # Step 1: Classify the ticket
            classification = classify_ticket(ticket_text)
            category = classification["category"]
            routing = classification["routing"]
            
            # Step 2: Detect urgency
            urgency_result = detect_urgency(ticket_text)
            urgency = urgency_result["urgency"]
            
            # Step 2.5: Check for explicit ticket creation request
            explicit_ticket_request = self._detect_ticket_request(ticket_text)
            if explicit_ticket_request:
                urgency = "HIGH" if urgency == "LOW" else urgency  # Upgrade urgency for explicit requests
            
            # Step 3: Retrieve relevant knowledge with similarity scores (threshold 0.70)
            docs_with_scores = self._retrieve_with_scores(ticket_text)
            docs = [doc for doc, _ in docs_with_scores]

            # Step 4: Check if we have sufficient knowledge
            if not docs_with_scores:
                # No relevant knowledge found; return a strict safe fallback.
                return {
                    "success": True,
                    "category": category,
                    "urgency": urgency,
                    "summary": self._generate_summary(ticket_text, category),
                    "draft_reply": "I could not find this information in the dataset. Please provide more details.",
                    "confidence": "Low",
                    "routing": routing,
                    "requires_clarification": True,
                    "clarification_prompt": "Please provide more details.",
                    "explicit_ticket_request": explicit_ticket_request,
                    "ticket_analysis": {
                        "classification_confidence": classification["confidence"],
                        "urgency_factors": urgency_result.get("factors", {}),
                        "requires_immediate_attention": urgency_result.get("requires_immediate_attention", False) or explicit_ticket_request
                    }
                }
            
            # Step 5: Build context from all retrieved documents.
            # We trust the retriever's threshold — no secondary keyword filter here
            # since that was causing valid docs to be silently discarded.
            context_parts = []
            for doc in docs:
                content = doc.page_content if hasattr(doc, 'page_content') else str(doc)
                if content.strip():
                    context_parts.append(content.strip())

            context = "\n\n".join(context_parts)

            # Step 5.5: Block weak retrieval context to prevent hallucination.
            if not self._has_relevant_context(ticket_text, docs):
                return {
                    "success": True,
                    "category": category,
                    "urgency": urgency,
                    "summary": self._generate_summary(ticket_text, category),
                    "draft_reply": "I could not find this information in the dataset. Please provide more details.",
                    "confidence": "Low",
                    "routing": routing,
                    "requires_clarification": True,
                    "clarification_prompt": "Please provide more details.",
                    "explicit_ticket_request": explicit_ticket_request,
                    "ticket_analysis": {
                        "classification_confidence": classification["confidence"],
                        "urgency_factors": urgency_result.get("factors", {}),
                        "requires_immediate_attention": urgency_result.get("requires_immediate_attention", False) or explicit_ticket_request
                    }
                }
            
            # Step 5.6: DATASET RETRIEVAL MODE — bypass LLM for structured record queries
            if _is_dataset_query(ticket_text):
                logging.info(f"Dataset query detected. Returning {len(docs)} records directly without LLM summarization.")
                formatted_records = format_dataset_records(docs)
                confidence = self._calculate_confidence(docs_with_scores, urgency_result)
                return {
                    "success": True,
                    "category": category,
                    "urgency": urgency,
                    "summary": self._generate_summary(ticket_text, category),
                    "draft_reply": formatted_records,
                    "confidence": confidence,
                    "routing": routing,
                    "requires_clarification": False,
                    "explicit_ticket_request": explicit_ticket_request,
                    "dataset_retrieval_mode": True,
                    "records_returned": len(docs),
                    "ticket_analysis": {
                        "classification_confidence": classification["confidence"],
                        "urgency_factors": urgency_result.get("factors", {}),
                        "requires_immediate_attention": urgency_result.get("requires_immediate_attention", False) or explicit_ticket_request
                    }
                }
            
            # Step 6: Generate AI response using LLM with STRICT GROUNDING PROMPT
            support_prompt = f"""You are a professional customer support agent for SupportSense AI.

CRITICAL RULES - YOU MUST FOLLOW THESE:
1. Use ONLY the retrieved dataset information in the "Retrieved Dataset Information" section below.
2. If the answer is not found in the retrieved dataset information, reply exactly: "I could not find this information in the dataset. Please provide more details."
3. NEVER make up product names, order IDs, prices, dates, or any specific details.
4. NEVER fabricate tracking numbers, refund amounts, or delivery dates.
5. Be concise and grounded in the retrieved dataset content.

Customer Query: {ticket_text}

Category: {category}
Urgency: {urgency}

Retrieved Dataset Information:
---
{context}
---

RESPOND ONLY BASED ON THE ABOVE RETRIEVED DATASET INFORMATION.
Do not use outside knowledge.

Generate a professional, grounded response (2-4 sentences):"""

            # Get LLM response
            llm_response = self.llm.invoke(support_prompt)
            draft_reply = llm_response.content if hasattr(llm_response, 'content') else str(llm_response)
            exact_fallback = "I could not find this information in the dataset. Please provide more details."

            # Enforce exact fallback text when model indicates no dataset match.
            if "could not find this information in the dataset" in draft_reply.lower():
                draft_reply = exact_fallback
            
            # Step 7: Calculate confidence
            confidence = self._calculate_confidence(docs_with_scores, urgency_result)
            
            # Step 8: Build structured response
            return {
                "success": True,
                "category": category,
                "urgency": urgency,
                "summary": self._generate_summary(ticket_text, category),
                "draft_reply": draft_reply.strip(),
                "confidence": confidence,
                "routing": routing,
                "requires_clarification": draft_reply.strip() == exact_fallback,
                "explicit_ticket_request": explicit_ticket_request,
                "ticket_analysis": {
                    "classification_confidence": classification["confidence"],
                    "classification_scores": classification.get("all_scores", {}),
                    "urgency_score": urgency_result.get("score", 0),
                    "urgency_factors": urgency_result.get("factors", {}),
                    "requires_immediate_attention": urgency_result.get("requires_immediate_attention", False) or explicit_ticket_request,
                    "sentiment_detected": urgency_result.get("sentiment_boost", 0) > 0,
                    "escalation_risk": urgency_result.get("escalation_risk", 0) > 0.2
                }
            }
            
        except Exception as e:
            logging.error(f"Error generating response: {str(e)}")
            return {
                "success": False,
                "error": str(e),
                "category": "Other",
                "urgency": "MEDIUM",
                "summary": "Error processing ticket",
                "draft_reply": "I apologize, but I'm experiencing a technical issue. Please try again or contact our support team directly.",
                "confidence": "Low",
                "routing": "Technical Support",
                "requires_clarification": True
            }
    
    def generate_quick_response(self, ticket_text: str) -> Dict[str, Any]:
        """
        Generate a quick response without full RAG retrieval.
        Useful for simple queries or when speed is priority.
        
        Args:
            ticket_text: The customer's support ticket text
            
        Returns:
            Basic structured response
        """
        # Classify and detect urgency
        classification = classify_ticket(ticket_text)
        urgency_result = detect_urgency(ticket_text)
        
        return {
            "success": True,
            "category": classification["category"],
            "urgency": urgency_result["urgency"],
            "summary": self._generate_summary(ticket_text, classification["category"]),
            "routing": classification["routing"],
            "confidence": classification["confidence"],
            "requires_immediate_attention": urgency_result.get("requires_immediate_attention", False)
        }


# Singleton instance
_generator = None

def get_response_generator() -> ResponseGenerator:
    """Get or create the ResponseGenerator singleton."""
    global _generator
    if _generator is None:
        _generator = ResponseGenerator()
    return _generator
