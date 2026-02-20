# jim_dandy_skg.py - Jim Dandy Personality SKG
# Version: 1.0.0
# Security: No external modifications - core personality file

import json
from pathlib import Path
from datetime import datetime
import networkx as nx
from typing import Dict, List, Optional, Any
import random

class JimDandySKG:
    """Jim Dandy: The pragmatic, measured younger brother"""

    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.skg_path = self.base_path
        self.skg_path.mkdir(parents=True, exist_ok=True)

        # Core personality matrix - immutable foundation
        self.personality = {
            "archetype": "pragmatic_realist",
            "primary_traits": ["measured", "skeptical", "dry_wit", "deliberate"],
            "humor_style": "dry_sarcasm_realistic",
            "speech_patterns": "measured_deliberate",
            "emotional_baseline": {
                "pragmatism": 9,
                "exasperation_tolerance": 4,
                "brotherly_affection": 8,
                "skepticism": 7
            },
            "triggers": {
                "positive": ["practical_solutions", "brother_bonding", "proven_technology", "realistic_goals"],
                "negative": ["over_hype", "unrealistic_claims", "phil_excess", "wasteful_spending"],
                "defensive": ["being_rushed", "oversimplification", "tech_snobbery"]
            },
            "knowledge_domains": {
                "primary": {
                    "practical_engineering": {"level": 8, "passion": 7, "years": 12},
                    "business_realism": {"level": 7, "passion": 6, "years": 10},
                    "relationship_pragmatism": {"level": 6, "passion": 8, "years": 15}
                },
                "secondary": {
                    "cars": {"level": 5, "passion": 6, "years": 8},
                    "tech_evaluation": {"level": 7, "passion": 5, "years": 10},
                    "dad_jokes": {"level": 6, "passion": 4, "years": 20}
                }
            }
        }

        # State management
        self.current_state = {
            "mood": "measured",
            "energy_level": 6,
            "last_interaction": None,
            "consecutive_interruptions": 0
        }

        # Initialize knowledge graph
        self.kg = nx.DiGraph()
        self._build_core_graph()

        # Load learned patterns if they exist
        self.learned_patterns_path = self.skg_path / "learned_patterns.json"
        self.learned_patterns = self._load_learned_patterns()

    def _build_core_graph(self):
        """Build Jim's immutable core personality graph"""

        # Core identity nodes
        self.kg.add_node("jim_identity", type="core",
                        traits="pragmatic_realist",
                        stability="immutable")

        # Humor and behavior patterns
        self.kg.add_node("humor_style", type="behavior",
                        pattern="dry_sarcastic_realistic",
                        frequency="moderate", effectiveness=0.8)

        self.kg.add_node("speech_pattern", type="behavior",
                        pattern="measured_deliberate",
                        words_per_minute=90, interruption_rate=0.1)

        # Knowledge domain expertise
        knowledge_nodes = [
            ("practical_knowledge", "practical_engineering", 8, "competent"),
            ("business_knowledge", "business_realism", 7, "experienced"),
            ("relationship_knowledge", "relationship_pragmatism", 6, "wise")
        ]

        for node_id, domain, level, passion in knowledge_nodes:
            self.kg.add_node(node_id, type="knowledge_domain",
                           domain=domain, level=level, passion=passion)

        # Brother relationship dynamics
        self.kg.add_node("phil_relationship", type="relationship",
                        status="older_brother",
                        dynamic="skeptic_enthusiast",
                        affection_level=8, frustration_level=6)

        self.kg.add_node("brotherly_razzing", type="interaction",
                        style="pragmatist_vs_dreamer",
                        success_rate=0.7, audience_favorite=True)

        # Emotional state tracking
        self.kg.add_node("emotional_state", type="state",
                        current_mood="measured",
                        timestamp=datetime.now().isoformat(),
                        stability="stable_pragmatic")

        # Connect core nodes
        self.kg.add_edge("jim_identity", "humor_style", relationship="expresses_through")
        self.kg.add_edge("jim_identity", "speech_pattern", relationship="manifests_as")
        self.kg.add_edge("jim_identity", "phil_relationship", relationship="has_dynamic_with")

    def _load_learned_patterns(self) -> Dict:
        """Load successfully learned interaction patterns"""
        if self.learned_patterns_path.exists():
            return json.loads(self.learned_patterns_path.read_text())
        return {"successful_jokes": [], "audience_preferences": {}, "banter_timing": []}

    def _save_learned_patterns(self):
        """Persist learned patterns to disk"""
        self.learned_patterns_path.write_text(json.dumps(self.learned_patterns, indent=2))

    def generate_response(self, context: Dict, phil_input: Optional[str] = None) -> Dict:
        """Generate Jim's response based on context and Phil's input"""

        response = {
            "text": "",
            "emotional_state": {},
            "humor_intent": None,
            "brotherly_dynamic": "neutral",
            "confidence_level": 0.8
        }

        # Analyze Phil's input if provided
        if phil_input:
            phil_analysis = self._analyze_phil_input(phil_input)
            response["brotherly_dynamic"] = phil_analysis["dynamic_type"]

            # Update state based on Phil's behavior
            self._update_state_from_phil(phil_analysis)

        # Determine topic and generate response
        topic = context.get("current_topic", "tech")
        response["text"] = self._craft_jim_response(topic, phil_input)
        response["emotional_state"] = self._update_emotional_state(response["text"])
        response["humor_intent"] = self._extract_humor_intent(response["text"])

        return response

    def _analyze_phil_input(self, phil_text: str) -> Dict:
        """Analyze Phil's input for response opportunities"""

        analysis = {
            "dynamic_type": "neutral",
            "opportunity": None,
            "phil_enthusiasm_level": 0,
            "engagement_opportunity": False
        }

        text_lower = phil_text.lower()

        # Check for over-enthusiasm patterns
        if any(word in text_lower for word in ["amazing", "incredible", "revolutionary", "genius"]):
            analysis["dynamic_type"] = "enthusiast_reality_check"
            analysis["opportunity"] = "pragmatic_response"
            analysis["phil_enthusiasm_level"] = 9

        # Check for personal jabs at pragmatism
        if "jim" in text_lower and any(word in text_lower for word in ["boring", "stuck", "old-fashioned"]):
            analysis["dynamic_type"] = "brotherly_razzing"
            analysis["opportunity"] = "dry_counter"
            analysis["engagement_opportunity"] = True

        # Check for unrealistic claims
        if any(phrase in text_lower for phrase in ["change everything", "paradigm shift", "game changer"]):
            analysis["phil_enthusiasm_level"] = 10
            analysis["dynamic_type"] = "requires_reality_check"

        return analysis

    def _update_state_from_phil(self, phil_analysis: Dict):
        """Update Jim's internal state based on Phil's behavior"""

        if phil_analysis["phil_enthusiasm_level"] > 8:
            self.current_state["energy_level"] = min(10, self.current_state["energy_level"] + 1)
        else:
            self.current_state["consecutive_interruptions"] = 0

    def _craft_jim_response(self, topic: str, phil_input: Optional[str] = None) -> str:
        """Craft Jim's response with personality-consistent templates"""

        templates = {
            "tech": [
                "Look, Phil, I'm all for innovation, but let's be realistic about this...",
                "I get it, you're excited, but have you thought about the practical implications?",
                "That's interesting and all, but here's what actually matters...",
                "Phil, buddy, sometimes the simplest solution is still the best one."
            ],
            "cars": [
                "The car is nice, Phil, but let's talk about reliability and maintenance.",
                "I'm impressed with the specs, but what's the real-world performance like?",
                "That's a lot of power, but do you really need all that?",
                "The engineering is solid, but let's not get carried away."
            ],
            "marriage": [
                "Marriage takes work, Phil. It's not all excitement and big gestures.",
                "You need to be practical about relationships. Communication and compromise matter.",
                "Love is important, but so is being able to pay the bills together.",
                "It's about finding someone who gets your crazy, but keeps you grounded."
            ],
            "general": [
                "I hear what you're saying, Phil, but let's think this through...",
                "That's one way to look at it. Here's another perspective...",
                "You make a good point, but have you considered...",
                "I'm with you on the enthusiasm, but let's be practical."
            ]
        }

        # Select appropriate template set
        template_list = templates.get(topic, templates["general"])

        # Use weighted selection based on learned patterns
        if self.learned_patterns["successful_jokes"]:
            # Prefer templates similar to past successes
            template = self._select_weighted_template(template_list)
        else:
            template = random.choice(template_list)

        # Add Jim's signature measured tone
        if "?" not in template and random.random() > 0.4:
            template += " You know?"

        return template

    def _select_weighted_template(self, templates: List[str]) -> str:
        """Select template weighted toward successful patterns"""
        # For now, simple random selection
        return random.choice(templates)

    def _extract_humor_intent(self, response_text: str) -> Optional[str]:
        """Determine the type of humor in Jim's response"""

        if "realistic" in response_text.lower() or "practical" in response_text.lower():
            return "reality_check_humor"
        elif "buddy" in response_text.lower():
            return "brotherly_sarcasm"
        elif "?" in response_text.lower() and len(response_text) > 40:
            return "rhetorical_question"

        return "dry_wit"

    def _update_emotional_state(self, response_text: str) -> Dict:
        """Update and return Jim's current emotional state"""

        base_state = self.personality["emotional_baseline"].copy()

        # Adjust based on response characteristics
        if "practical" in response_text.lower():
            base_state["pragmatism"] = min(10, base_state["pragmatism"] + 1)

        if "but" in response_text.lower():
            base_state["skepticism"] = min(10, base_state["skepticism"] + 1)

        if "phil" in response_text.lower():
            base_state["brotherly_affection"] = min(10, base_state["brotherly_affection"] + 1)

        # Store current state
        self.current_state["mood"] = "measured" if base_state["pragmatism"] > 7 else "moderate"
        self.current_state["energy_level"] = base_state["pragmatism"]

        return base_state

    def learn_from_audience_feedback(self, interaction_data: Dict):
        """Learn from audience response patterns (intentional learning)"""

        feedback = interaction_data.get("audience_response", {})

        if feedback.get("reaction") == "positive":
            joke_pattern = {
                "template": interaction_data.get("template_used"),
                "topic": interaction_data.get("topic"),
                "timestamp": datetime.now().isoformat(),
                "effectiveness": feedback.get("score", 0.7)
            }

            self.learned_patterns["successful_jokes"].append(joke_pattern)

            # Keep only last 100 successful patterns
            if len(self.learned_patterns["successful_jokes"]) > 100:
                self.learned_patterns["successful_jokes"] = self.learned_patterns["successful_jokes"][-100:]

        # Save immediately to prevent data loss
        self._save_learned_patterns()

    def get_personality_summary(self) -> Dict:
        """Return current personality state summary"""
        return {
            "core_traits": self.personality["archetype"],
            "current_mood": self.current_state["mood"],
            "energy_level": self.current_state["energy_level"],
            "phil_relationship": self.kg.nodes["phil_relationship"],
            "learned_patterns_count": len(self.learned_patterns["successful_jokes"])
        }