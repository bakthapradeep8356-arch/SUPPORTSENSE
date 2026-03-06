"""
Urgency Detector Module
Detects the urgency level of support tickets based on keywords,
patterns, and contextual signals.
"""

import re
from typing import Dict, List, Tuple
from dataclasses import dataclass
from enum import Enum


class UrgencyLevel(Enum):
    """Urgency level enumeration."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class UrgencySignal:
    """Configuration for an urgency signal."""
    keywords: List[str]
    patterns: List[str]
    weight: float  # Contribution to urgency score


# Urgency signals configuration
URGENCY_SIGNALS = {
    "critical": UrgencySignal(
        keywords=[
            "urgent", "urgently", "immediately", "asap", "emergency",
            "critical", "severe", "serious", "cannot wait", "right now",
            "very important", "extremely", "desperately"
        ],
        patterns=[
            r"(need|require|want).*(urgent|immediate|asap|now)",
            r"(cannot|can['']t).*(wait|delay)",
            r"(please|pls).*(urgent|help|asap)",
        ],
        weight=1.0
    ),
    "financial_loss": UrgencySignal(
        keywords=[
            "money deducted", "payment failed", "double charged", "overcharged",
            "wrong amount", "money lost", "deducted twice", "charged twice",
            "fraud", "unauthorized", "stolen", "scam", "hacked"
        ],
        patterns=[
            r"(money|amount|payment).*(deducted|charged|taken|lost).*(not|but|without)",
            r"(deducted|charged).*(twice|double|multiple)",
            r"(fraud|unauthorized|stolen|hacked)",
        ],
        weight=1.0
    ),
    "account_blocked": UrgencySignal(
        keywords=[
            "account locked", "locked out", "blocked", "suspended",
            "cannot access", "access denied", "banned"
        ],
        patterns=[
            r"(account|profile).*(locked|blocked|suspended|banned)",
            r"(locked|blocked).*(out|access)",
            r"(cannot|can['']t|unable).*(access|login|use)",
        ],
        weight=0.9
    ),
    "order_missing": UrgencySignal(
        keywords=[
            "order missing", "not delivered", "never received", "lost order",
            "package lost", "missing package", "delivery failed"
        ],
        patterns=[
            r"(order|package|delivery).*(missing|lost|not\s*arrived|never)",
            r"(not|never|hasn['']t).*(received|delivered|arrived)",
        ],
        weight=0.8
    ),
    "time_sensitive": UrgencySignal(
        keywords=[
            "deadline", "time-sensitive", "limited time", "expiring",
            "event", "gift", "birthday", "wedding", "anniversary"
        ],
        patterns=[
            r"(need|required|must).*(by|before|deadline)",
            r"(gift|event).*(tomorrow|today|urgent)",
        ],
        weight=0.7
    ),
    "delay": UrgencySignal(
        keywords=[
            "delayed", "delay", "waiting", "waited", "taking too long",
            "too slow", "still waiting", "pending", "days", "weeks"
        ],
        patterns=[
            r"(waiting|waited).*(days|weeks|long|still)",
            r"(still|been).*(pending|waiting|processing)",
            r"(taking|took).*(too\s*long|forever)",
        ],
        weight=0.5
    ),
    "general_inquiry": UrgencySignal(
        keywords=[
            "question", "wondering", "curious", "information", "info",
            "details", "how to", "what is", "where can", "general"
        ],
        patterns=[
            r"(what|how|where|when|can\s*i)",
            r"(question|inquiry|information)",
        ],
        weight=0.1
    )
}


class UrgencyDetector:
    """
    Detects urgency level of support tickets.
    Uses weighted scoring based on multiple urgency signals.
    """
    
    def __init__(self):
        self.signals = URGENCY_SIGNALS
        # Thresholds for urgency levels
        self.high_threshold = 0.5
        self.medium_threshold = 0.2
    
    def _preprocess_text(self, text: str) -> str:
        """Preprocess text for analysis."""
        text = text.lower()
        text = ' '.join(text.split())
        return text
    
    def _calculate_signal_score(self, text: str, signal: UrgencySignal) -> float:
        """Calculate score for a single urgency signal."""
        text_lower = text.lower()
        
        # Keyword matches
        keyword_matches = sum(1 for kw in signal.keywords if kw.lower() in text_lower)
        keyword_score = keyword_matches / len(signal.keywords) if signal.keywords else 0
        
        # Pattern matches
        pattern_matches = sum(1 for p in signal.patterns if re.search(p, text_lower, re.IGNORECASE))
        pattern_score = pattern_matches / len(signal.patterns) if signal.patterns else 0
        
        # Combined score weighted by signal weight
        combined = ((keyword_score * 0.4) + (pattern_score * 0.6)) * signal.weight
        return combined
    
    def _detect_negative_sentiment(self, text: str) -> float:
        """Detect negative sentiment as urgency booster."""
        negative_words = [
            "angry", "frustrated", "upset", "disappointed", "furious",
            "terrible", "awful", "worst", "horrible", "unacceptable",
            "disgusted", "outraged", "fed up", "ridiculous"
        ]
        text_lower = text.lower()
        matches = sum(1 for word in negative_words if word in text_lower)
        return min(matches * 0.1, 0.3)  # Cap at 0.3 boost
    
    def _detect_escalation_indicators(self, text: str) -> float:
        """Detect indicators of potential escalation."""
        escalation_patterns = [
            r"(legal|lawyer|sue|court|complaint)",
            r"(social\s*media|twitter|facebook|review)",
            r"(never|again|last\s*time|done\s*with)",
            r"(consumer\s*forum|report|escalate)",
        ]
        text_lower = text.lower()
        matches = sum(1 for p in escalation_patterns if re.search(p, text_lower))
        return min(matches * 0.15, 0.4)  # Cap at 0.4 boost
    
    def detect(self, text: str) -> Dict:
        """
        Detect urgency level of a support ticket.
        
        Args:
            text: The ticket text to analyze
            
        Returns:
            Dict with urgency level, confidence, and analysis details
        """
        processed_text = self._preprocess_text(text)
        
        # Calculate scores for each signal
        signal_scores = {}
        for signal_name, signal in self.signals.items():
            score = self._calculate_signal_score(processed_text, signal)
            if score > 0:
                signal_scores[signal_name] = round(score, 3)
        
        # Calculate base urgency score
        base_score = sum(signal_scores.values())
        
        # Apply boosters
        sentiment_boost = self._detect_negative_sentiment(processed_text)
        escalation_boost = self._detect_escalation_indicators(processed_text)
        
        # Final score
        final_score = min(base_score + sentiment_boost + escalation_boost, 1.0)
        
        # Determine urgency level
        if final_score >= self.high_threshold:
            urgency = UrgencyLevel.HIGH
            confidence = "High" if final_score >= 0.7 else "Medium"
        elif final_score >= self.medium_threshold:
            urgency = UrgencyLevel.MEDIUM
            confidence = "High" if final_score >= 0.35 else "Medium"
        else:
            urgency = UrgencyLevel.LOW
            confidence = "High" if final_score < 0.1 else "Medium"
        
        # Identify primary urgency factors
        primary_factors = sorted(signal_scores.items(), key=lambda x: -x[1])[:3]
        
        return {
            "urgency": urgency.value,
            "confidence": confidence,
            "score": round(final_score, 3),
            "factors": {k: v for k, v in primary_factors},
            "sentiment_boost": round(sentiment_boost, 3),
            "escalation_risk": round(escalation_boost, 3),
            "requires_immediate_attention": urgency == UrgencyLevel.HIGH and final_score >= 0.6
        }
    
    def get_urgency_summary(self, urgency_result: Dict) -> str:
        """Generate a human-readable urgency summary."""
        urgency = urgency_result["urgency"]
        factors = urgency_result.get("factors", {})
        
        if urgency == "HIGH":
            summary = "⚠️ HIGH PRIORITY: "
            if "financial_loss" in factors:
                summary += "Financial issue requiring immediate attention."
            elif "account_blocked" in factors:
                summary += "Account access issue - customer blocked."
            elif "order_missing" in factors:
                summary += "Missing order/delivery issue."
            else:
                summary += "Customer indicates urgent matter."
        elif urgency == "MEDIUM":
            summary = "📋 MEDIUM PRIORITY: "
            if "delay" in factors:
                summary += "Customer experiencing delays/waiting."
            else:
                summary += "Standard support request, timely response needed."
        else:
            summary = "📝 LOW PRIORITY: General inquiry or question."
        
        return summary


# Singleton instance
_detector = None

def get_detector() -> UrgencyDetector:
    """Get or create the detector singleton."""
    global _detector
    if _detector is None:
        _detector = UrgencyDetector()
    return _detector


def detect_urgency(text: str) -> Dict:
    """
    Convenience function to detect urgency.
    
    Args:
        text: Ticket text to analyze
        
    Returns:
        Urgency detection result dict
    """
    return get_detector().detect(text)
