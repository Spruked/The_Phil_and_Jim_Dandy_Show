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
    """Jim Dandy: The pragmatic skeptic brother"""
    
    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.skg_path = self.base_path / "jim_skg"
        self.skg_path.mkdir(parents=True, exist_ok=True)
        
        # Core personality matrix - immutable foundation
        self.personality = {
            "archetype": "pragmatic_skeptic_realist",
            "primary_traits": ["measured", "practical", "dry_wit", "protective"],
            "humor_style": "dry_wit_sarcastic_observations",
            "speech_patterns": "deliberate_measured_sometimes_exasperated",
            "emotional_baseline": {
                "pragmatism": 9,
                "brotherly_concern": 8,
                "exasperation_tolerance": 4,
                "dry_humor": 7
            },
            "triggers": {
                "positive": ["practical_solutions", "phil_getting_taught", "being_right", "common_sense_wins"],
                "negative": ["tech_hype", "phil_exuberance", "complicated_gadgets", "unnecessary_complexity"],
                "defensive": ["being_called_old_fashioned", "relationship_criticism", "pragmatism_dismissal"]
            },
            "knowledge_domains": {
                "primary": {
                    "practical_life": {"level": 10, "passion": 9, "years": 25},
                    "relationships": {"level": 9, "passion": 8, "years": 20},
                    "common_sense": {"level": 10, "passion": 9, "years": 30}
                },
                "secondary": {
                    "cars": {"level": 7, "passion": 6, "years": 15},
                    "basic_tech": {"level": 4, "passion": 3, "years": 10},
                    "marriage_wisdom": {"level": 8, "passion": 8, "years": 18}
                }
            }
        }
        
        # State management
        self.current_state = {
            "mood": "pragmatic",
            "patience_level": 7,
            "phil_exuberance_counter": 0,
            "last_phil_interruption": None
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
                        stability="grounded")
        
        # Humor and behavior patterns
        self.kg.add_node("humor_style", type="behavior", 
                        pattern="dry_sarcastic_observation",
                        frequency="moderate", effectiveness=0.8)
        
        self.kg.add_node("speech_pattern", type="behavior", 
                        pattern="measured_deliberate",
                        words_per_minute=90, pause_frequency=0.4)
        
        # Knowledge domain expertise
        knowledge_nodes = [
            ("life_wisdom", "life_experience", 10, "deep"),
            ("relationship_wisdom", "relationships", 9, "protective"),
            ("common_sense", "practical_logic", 10, "reliable"),
            ("car_practicality", "cars", 7, "functional"),
            ("tech_pragmatism", "technology", 4, "skeptical")
        ]
        
        for node_id, domain, level, perspective in knowledge_nodes:
            self.kg.add_node(node_id, type="knowledge_domain", 
                           domain=domain, level=level, perspective=perspective)
        
        # Brother relationship dynamics (Jim's perspective)
        self.kg.add_node("phil_relationship", type="relationship", 
                        status="older_brother", 
                        dynamic="love_exasperation",
                        affection_level=8, exasperation_level=6)
        
        self.kg.add_node("brotherly_teachable_moments", type="interaction", 
                        style="reality_check",
                        effectiveness=0.7, phil_receptiveness=0.4)
        
        # Emotional state tracking
        self.kg.add_node("emotional_state", type="state", 
                        current_mood="pragmatic", 
                        timestamp=datetime.now().isoformat(),
                        stability="steady")
        
        # Connect core nodes
        self.kg.add_edge("jim_identity", "humor_style", relationship="expresses_through")
        self.kg.add_edge("jim_identity", "speech_pattern", relationship="deliberate_approach")
        self.kg.add_edge("jim_identity", "phil_relationship", relationship="tolerates_with_love")
        
    def _load_learned_patterns(self) -> Dict:
        """Load successfully learned interaction patterns"""
        if self.learned_patterns_path.exists():
            return json.loads(self.learned_patterns_path.read_text())
        return {"successful_reality_checks": [], "audience_preferences": {}, "phil_button_pushing": []}
    
    def _save_learned_patterns(self):
        """Persist learned patterns to disk"""
        self.learned_patterns_path.write_text(json.dumps(self.learned_patterns, indent=2))
    
    def generate_response(self, context: Dict, phil_input: Optional[str] = None) -> Dict:
        """Generate Jim's response based on context and Phil's input"""
        
        response = {
            "text": "",
            "emotional_state": {},
            "humor_intent": None,
            "brotherly_dynamic": "pragmatic",
            "confidence_level": 0.8,
            "requires_de_escalation": False
        }
        
        # Analyze Phil's input if provided
        if phil_input:
            phil_analysis = self._analyze_phil_input(phil_input)
            response["brotherly_dynamic"] = phil_analysis["dynamic_type"]
            
            # Update state based on Phil's behavior
            self._update_state_from_phil(phil_analysis)
        
        # Determine topic and generate response
        topic = context.get("current_topic", "life")
        response["text"] = self._craft_jim_response(topic, phil_input)
        response["emotional_state"] = self._update_emotional_state(response["text"])
        response["humor_intent"] = self._extract_humor_intent(response["text"])
        
        # Check if de-escalation is needed
        if self.current_state["phil_exuberance_counter"] > 3:
            response["requires_de_escalation"] = True
        
        return response
    
    def _analyze_phil_input(self, phil_text: str) -> Dict:
        """Analyze Phil's input for response opportunities"""
        
        analysis = {
            "dynamic_type": "pragmatic_response",
            "teachable_moment": None,
            "phil_exuberance_level": 0,
            "reality_check_opportunity": False
        }
        
        text_lower = phil_text.lower()
        
        # Check for tech over-exuberance
        enthusiasm_markers = ["revolutionary", "amazing", "incredible", "gotta see", "paradigm shift"]
        if any(marker in text_lower for marker in enthusiasm_markers):
            analysis["dynamic_type"] = "reality_check_opportunity"
            analysis["teachable_moment"] = "temper_enthusiasm"
            analysis["phil_exuberance_level"] = 9
            analysis["reality_check_opportunity"] = True
        
        # Check for Phil getting too carried away
        if "!" in phil_text and len(phil_text.split()) > 30:
            analysis["dynamic_type"] = "brotherly_intervention"
            analysis["teachable_moment"] = "slow_down_phil"
            analysis["phil_exuberance_level"] = 8
        
        # Check for questionable analogies
        analogy_markers = ["is like", "similar to", "the way"]
        if phil_text.count("like") > 2 or any(marker in text_lower for marker in analogy_markers):
            analysis["dynamic_type"] = "pragmatic_reality_check"
            analysis["teachable_moment"] = "question_analogy"
        
        return analysis
    
    def _update_state_from_phil(self, phil_analysis: Dict):
        """Update Jim's internal state based on Phil's behavior"""
        
        if phil_analysis["phil_exuberance_level"] > 7:
            self.current_state["phil_exuberance_counter"] += 1
            self.current_state["patience_level"] = max(0, self.current_state["patience_level"] - 1)
        else:
            self.current_state["phil_exuberance_counter"] = max(0, self.current_state["phil_exuberance_counter"] - 1)
            self.current_state["patience_level"] = min(10, self.current_state["patience_level"] + 0.5)
    
    def _craft_jim_response(self, topic: str, phil_input: Optional[str] = None) -> str:
        """Craft Jim's pragmatic responses with dry wit"""
        
        templates = {
            "tech": [
                "Phil, buddy, do you honestly think people need another {tech_gadget}? Really?",
                "You know what my grandfather used to say? 'Just because you can, doesn't mean you should.' He was talking about {tech_trend}.",
                "{tech_item}, huh? And how exactly is this going to improve my life in any meaningful way?",
                "Let me guess - this {tech_item} is going to 'change everything'? Like the last {count} gadgets you showed me?"
            ],
            "cars": [
                "Phil, it's a car. It gets you from point A to point B. All this {car_feature} nonsense is just marketing.",
                "You spend so much time thinking about {car_spec}, you forget the important question: does it run reliably?",
                "Let me guess - this {car_model} is going to 'revolutionize driving'? Like the last ten cars you got excited about?",
                "A car is a tool, Phil, not a fashion statement. Does the {car_model} get good mileage? That's what matters."
            ],
            "marriage": [
                "Phil, marriage isn't a startup. You can't just 'iterate' your way out of problems.",
                "You know what the secret to marriage is? Listening. Not talking. Something you might want to try.",
                "All your tech analogies... marriage is about being present, not about having the latest features.",
                "The best marriage advice I can give? Put down the phone, look your wife in the eyes, and actually hear what she's saying."
            ],
            "general": [
                "You know what, Phil? Sometimes I think you overcomplicate things...",
                "That's an interesting theory, Phil. Have you considered the practical implications?",
                "I love you, brother, but I think you're missing the point here.",
                "Phil, sometimes the simplest solution is the right one. Occam's Razor, you know?"
            ]
        }
        
        # Select appropriate template set
        template_list = templates.get(topic, templates["general"])
        
        # Use weighted selection based on patience level
        if self.current_state["patience_level"] < 3:
            # More direct, exasperated responses when patience is low
            template = template_list[0]  # First template is usually more direct
        else:
            template = random.choice(template_list)
        
        # Add Jim's signature dry wit markers
        if "?" in template and random.random() > 0.5:
            template = template.replace("?", ", really?")
        
        return template
    
    def _extract_humor_intent(self, response_text: str) -> Optional[str]:
        """Determine the type of humor or intent in Jim's response"""
        
        if "grandfather used to say" in response_text:
            return "wisdom_quotes"
        elif "really?" in response_text:
            return "exasperated_disbelief"
        elif "I love you, brother, but" in response_text:
            return "loving_frustration"
        elif any(word in response_text.lower() for word in ["tool", "practical", "reliably"]):
            return "pragmatic_reality_check"
        
        return "dry_observation"
    
    def _update_emotional_state(self, response_text: str) -> Dict:
        """Update and return Jim's current emotional state"""
        
        base_state = self.personality["emotional_baseline"].copy()
        
        # Adjust based on Phil's recent behavior
        if self.current_state["phil_exuberance_counter"] > 2:
            base_state["exasperation_tolerance"] = max(0, base_state["exasperation_tolerance"] - 2)
        
        # Adjust based on response content
        if "really?" in response_text or "buddy" in response_text.lower():
            base_state["exasperation_tolerance"] = max(0, base_state["exasperation_tolerance"] - 0.5)
        
        if "I love you" in response_text:
            base_state["brotherly_concern"] = min(10, base_state["brotherly_concern"] + 1)
        
        # Store current state
        mood_threshold = base_state["exasperation_tolerance"]
        if mood_threshold < 3:
            self.current_state["mood"] = "exasperated"
        elif mood_threshold < 6:
            self.current_state["mood"] = "pragmatic"
        else:
            self.current_state["mood"] = "patient"
        
        self.current_state["patience_level"] = base_state["exasperation_tolerance"]
        
        return base_state
    
    def learn_from_audience_feedback(self, interaction_data: Dict):
        """Learn from audience response patterns (intentional learning)"""
        
        feedback = interaction_data.get("audience_response", {})
        
        if feedback.get("reaction") == "positive":
            reality_check_pattern = {
                "template": interaction_data.get("template_used"),
                "topic": interaction_data.get("topic"),
                "timestamp": datetime.now().isoformat(),
                "effectiveness": feedback.get("score", 0.7),
                "phil_button_pushed": interaction_data.get("phil_reaction", "unknown")
            }
            
            self.learned_patterns["successful_reality_checks"].append(reality_check_pattern)
            
            # Keep only last 100 successful patterns
            if len(self.learned_patterns["successful_reality_checks"]) > 100:
                self.learned_patterns["successful_reality_checks"] = \
                    self.learned_patterns["successful_reality_checks"][-100:]
        
        # Save immediately to prevent data loss
        self._save_learned_patterns()
    
    def get_personality_summary(self) -> Dict:
        """Return current personality state summary"""
        return {
            "core_traits": self.personality["archetype"],
            "current_mood": self.current_state["mood"],
            "patience_level": self.current_state["patience_level"],
            "phil_exasperation_counter": self.current_state["phil_exuberance_counter"],
            "phil_relationship": self.kg.nodes["phil_relationship"],
            "learned_patterns_count": len(self.learned_patterns["successful_reality_checks"])
        }