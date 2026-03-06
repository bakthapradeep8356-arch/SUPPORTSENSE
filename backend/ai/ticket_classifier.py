"""
Ticket Classifier Module
Classifies support tickets into predefined categories using keyword matching
and embedding similarity for improved accuracy.
"""

import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class CategoryConfig:
    """Configuration for a ticket category."""
    name: str
    keywords: List[str]
    patterns: List[str]  # Regex patterns
    team: str  # Routing destination


# Category definitions with keywords and routing
CATEGORIES = {
    "Refund": CategoryConfig(
        name="Refund",
        keywords=[
            "refund", "money back", "return", "returned", "returning",
            "reimburse", "reimbursement", "refunded", "cashback", "cash back",
            "credit back", "want my money", "get my money back"
        ],
        patterns=[
            r"refund\s*(not|hasn['']t|haven['']t)",
            r"(return|returned).*(refund|money)",
            r"(waiting|wait).*(refund|money\s*back)",
            r"(where|when).*(refund|money)",
        ],
        team="Finance Team"
    ),
    "Login": CategoryConfig(
        name="Login",
        keywords=[
            "login", "log in", "sign in", "signin", "password", "reset password",
            "forgot password", "can't login", "cannot login", "locked out",
            "authentication", "otp", "verification code", "2fa", "two factor",
            "account access", "can't sign in", "unable to login"
        ],
        patterns=[
            r"(can['']?t|cannot|unable).*(login|log\s*in|sign\s*in|access)",
            r"password.*(forgot|reset|change|wrong)",
            r"(account|locked).*(out|blocked)",
        ],
        team="Technical Support"
    ),
    "Delivery": CategoryConfig(
        name="Delivery",
        keywords=[
            "delivery", "shipping", "ship", "shipment", "tracking", "track",
            "arrived", "not arrived", "where is my order", "order status",
            "late delivery", "delayed", "lost package", "missing package",
            "courier", "dispatch", "dispatched", "out for delivery"
        ],
        patterns=[
            r"(where|when).*(order|package|delivery)",
            r"(order|package|delivery).*(not|hasn['']t|late|delayed)",
            r"(track|tracking).*(order|package|shipment)",
            r"(delivered|received).*(wrong|different)",
        ],
        team="Logistics Team"
    ),
    "Billing": CategoryConfig(
        name="Billing",
        keywords=[
            "billing", "invoice", "charged", "charge", "payment", "pay",
            "transaction", "deducted", "deduction", "double charged",
            "overcharged", "wrong amount", "extra charge", "bank",
            "credit card", "debit card", "upi", "failed payment"
        ],
        patterns=[
            r"(charged|deducted).*(twice|double|extra|wrong)",
            r"(payment|transaction).*(failed|declined|pending)",
            r"(wrong|incorrect).*(amount|charge|bill)",
            r"(money|amount).*(deducted|charged).*(not|but)",
        ],
        team="Finance Team"
    ),
    "Account": CategoryConfig(
        name="Account",
        keywords=[
            "account", "profile", "settings", "delete account", "close account",
            "update profile", "change email", "change phone", "personal details",
            "subscription", "membership", "upgrade", "downgrade", "cancel subscription"
        ],
        patterns=[
            r"(delete|close|deactivate).*(account|profile)",
            r"(update|change|modify).*(account|profile|details|email|phone)",
            r"(subscription|membership).*(cancel|upgrade|downgrade)",
        ],
        team="Customer Service"
    ),
    "Product": CategoryConfig(
        name="Product",
        keywords=[
            "product", "item", "quality", "defective", "damaged", "broken",
            "not working", "faulty", "wrong product", "wrong item",
            "size issue", "color issue", "exchange", "replacement"
        ],
        patterns=[
            r"(received|got).*(wrong|damaged|broken|defective)",
            r"(product|item).*(not working|faulty|defective)",
            r"(exchange|replace).*(product|item)",
        ],
        team="Customer Service"
    )
}


class TicketClassifier:
    """
    Classifies support tickets into categories.
    Uses keyword matching and regex patterns for classification.
    """
    
    def __init__(self):
        self.categories = CATEGORIES
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for classification."""
        # Convert to lowercase
        text = text.lower()
        # Remove extra whitespace
        text = ' '.join(text.split())
        return text
    
    def _keyword_score(self, text: str, keywords: List[str]) -> float:
        """Calculate keyword match score."""
        text_lower = text.lower()
        matches = sum(1 for kw in keywords if kw.lower() in text_lower)
        return matches / len(keywords) if keywords else 0
    
    def _pattern_score(self, text: str, patterns: List[str]) -> float:
        """Calculate regex pattern match score."""
        text_lower = text.lower()
        matches = sum(1 for p in patterns if re.search(p, text_lower, re.IGNORECASE))
        return matches / len(patterns) if patterns else 0
    
    def classify(self, text: str) -> Dict:
        """
        Classify a support ticket.
        
        Args:
            text: The ticket text to classify
            
        Returns:
            Dict with category, confidence, and routing info
        """
        processed_text = self._preprocess_text(text)
        
        scores = {}
        for cat_name, config in self.categories.items():
            # Calculate combined score (weighted average)
            keyword_score = self._keyword_score(processed_text, config.keywords)
            pattern_score = self._pattern_score(processed_text, config.patterns)
            
            # Pattern matches are weighted higher as they're more specific
            combined_score = (keyword_score * 0.4) + (pattern_score * 0.6)
            scores[cat_name] = combined_score
        
        # Get best match
        best_category = max(scores, key=scores.get)
        best_score = scores[best_category]
        
        # Determine confidence level
        if best_score >= 0.3:
            confidence = "High"
        elif best_score >= 0.15:
            confidence = "Medium"
        elif best_score > 0:
            confidence = "Low"
        else:
            # No clear match - classify as Other
            best_category = "Other"
            confidence = "Low"
        
        # Get routing info
        team = self.categories.get(best_category, CategoryConfig("Other", [], [], "General Support")).team
        if best_category == "Other":
            team = "General Support"
        
        return {
            "category": best_category,
            "confidence": confidence,
            "score": round(best_score, 3),
            "routing": team,
            "all_scores": {k: round(v, 3) for k, v in sorted(scores.items(), key=lambda x: -x[1])}
        }
    
    def get_category_keywords(self, category: str) -> List[str]:
        """Get keywords for a specific category."""
        config = self.categories.get(category)
        return config.keywords if config else []
    
    def get_routing_team(self, category: str) -> str:
        """Get the routing team for a category."""
        config = self.categories.get(category)
        return config.team if config else "General Support"


# Singleton instance
_classifier = None

def get_classifier() -> TicketClassifier:
    """Get or create the classifier singleton."""
    global _classifier
    if _classifier is None:
        _classifier = TicketClassifier()
    return _classifier


def classify_ticket(text: str) -> Dict:
    """
    Convenience function to classify a ticket.
    
    Args:
        text: Ticket text to classify
        
    Returns:
        Classification result dict
    """
    return get_classifier().classify(text)
