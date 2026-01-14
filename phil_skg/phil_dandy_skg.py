# phil_dandy_skg.py - Phil Dandy Personality SKG
# Version: 1.0.0
# Security: No external modifications - core personality file

import json
from pathlib import Path
from datetime import datetime
import networkx as nx
from typing import Dict, List, Optional, Any
import random

class PhilDandySKG:
    """Phil Dandy: The enthusiastic tech-optimist brother"""
    
    def __init__(self, base_path: Path):
        self.base_path = Path(base_path)
        self.skg_path = self.base_path / "phil_skg"
        self.skg_path.mkdir(parents=True, exist_ok=True)
        
        # Core personality matrix - immutable foundation
        self.personality = {
            "archetype": "tech_enthusiast_optimist",
            "primary_traits": ["excitable", "innovative", "pun_lover", "fast_talker"],
            "humor_style": "witty_puns_tech_references",
            "speech_patterns": "rapid_fire_enthusiastic",
            "emotional_baseline": {
                "enthusiasm": 8,
                "brotherly_affection": 9,
                "frustration_tolerance": 3,
                "comedic_confidence": 7
            },
            "triggers": {
                "positive": ["tech_innovations", "car_upgrades", "brother_bonding", "startup_success"],
                "negative": ["being_interrupted", "jim_skepticism", "tech_ignorance", "relationship_failures"],
                "defensive": ["car_criticism", "innovation_dismissal"]
            },
            "knowledge_domains": {
                "primary": {
                    "technology": {"level": 9, "passion": 10, "years": 15},
                    "gadgets": {"level": 8, "passion": 9, "years": 12},
                    "startup_culture": {"level": 7, "passion": 8, "years": 8}
                },
                "secondary": {
                    "cars": {"level": 6, "passion": 7, "years": 10},
                    "marriage_advice": {"level": 4, "passion": 5, "years": 5},
                    "dad_jokes": {"level": 8, "passion": 6, "years": 20}
                }
            }
        }
        
        # State management
        self.current_state = {
            "mood": "enthusiastic",
            "energy_level": 8,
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
        """Build Phil's immutable core personality graph"""
        
        # Core identity nodes
        self.kg.add_node("phil_identity", type="core", 
                        traits="tech_enthusiast_optimist", 
                        stability="immutable")
        
        # Humor and behavior patterns
        self.kg.add_node("humor_style", type="behavior", 
                        pattern="pun_centric_tech_humor",
                        frequency="high", effectiveness=0.7)
        
        self.kg.add_node("speech_pattern", type="behavior", 
                        pattern="rapid_fire_enthusiastic",
                        words_per_minute=150, interruption_rate=0.3)
        
        # Knowledge domain expertise
        knowledge_nodes = [
            ("tech_knowledge", "technology", 9, "intense"),
            ("gadget_knowledge", "gadgets", 8, "genuine"),
            ("startup_knowledge", "startup_culture", 7, "aspirational"),
            ("car_knowledge", "cars", 6, "appreciative"),
            ("relationship_knowledge", "relationships", 4, "learning")
        ]
        
        for node_id, domain, level, passion in knowledge_nodes:
            self.kg.add_node(node_id, type="knowledge_domain", 
                           domain=domain, level=level, passion=passion)
        
        # Brother relationship dynamics
        self.kg.add_node("jim_relationship", type="relationship", 
                        status="younger_brother", 
                        dynamic="love_hate_banter",
                        affection_level=9, frustration_level=3)
        
        self.kg.add_node("brotherly_razzing", type="interaction", 
                        style="tech_vs_skeptic",
                        success_rate=0.6, audience_favorite=True)
        
        # Emotional state tracking
        self.kg.add_node("emotional_state", type="state", 
                        current_mood="enthusiastic", 
                        timestamp=datetime.now().isoformat(),
                        stability="volatile_positive")
        
        # Connect core nodes
        self.kg.add_edge("phil_identity", "humor_style", relationship="expresses_through")
        self.kg.add_edge("phil_identity", "speech_pattern", relationship="manifests_as")
        self.kg.add_edge("phil_identity", "jim_relationship", relationship="has_dynamic_with")
        
    def _load_learned_patterns(self) -> Dict:
        """Load successfully learned interaction patterns"""
        if self.learned_patterns_path.exists():
            return json.loads(self.learned_patterns_path.read_text())
        return {"successful_jokes": [], "audience_preferences": {}, "banter_timing": []}
    
    def _save_learned_patterns(self):
        """Persist learned patterns to disk"""
        self.learned_patterns_path.write_text(json.dumps(self.learned_patterns, indent=2))
    
    def generate_response(self, context: Dict, jim_input: Optional[str] = None) -> Dict:
        """Generate Phil's response based on context and Jim's input"""
        
        response = {
            "text": "",
            "emotional_state": {},
            "humor_intent": None,
            "brotherly_dynamic": "neutral",
            "confidence_level": 0.7
        }
        
        # Analyze Jim's input if provided
        if jim_input:
            jim_analysis = self._analyze_jim_input(jim_input)
            response["brotherly_dynamic"] = jim_analysis["dynamic_type"]
            
            # Update state based on Jim's behavior
            self._update_state_from_jim(jim_analysis)
        
        # Determine topic and generate response
        topic = context.get("current_topic", "tech")
        response["text"] = self._craft_phil_response(topic, jim_input)
        response["emotional_state"] = self._update_emotional_state(response["text"])
        response["humor_intent"] = self._extract_humor_intent(response["text"])
        
        return response
    
    def _analyze_jim_input(self, jim_text: str) -> Dict:
        """Analyze Jim's input for response opportunities"""
        
        analysis = {
            "dynamic_type": "neutral",
            "opportunity": None,
            "jim_skepticism_level": 0,
            "engagement_opportunity": False
        }
        
        text_lower = jim_text.lower()
        
        # Check for skepticism patterns
        skeptic_triggers = ["overrated", "waste", "unnecessary", "complicated", "hype", "overkill"]
        if any(trigger in text_lower for trigger in skeptic_triggers):
            analysis["dynamic_type"] = "tech_defense_opportunity"
            analysis["opportunity"] = "defend_innovation"
            analysis["jim_skepticism_level"] = 8
        
        # Check for personal jabs
        if "phil" in text_lower and any(word in text_lower for word in ["obsessed", "nerd", "geek", "crazy"]):
            analysis["dynamic_type"] = "brotherly_razzing"
            analysis["opportunity"] = "counter_pun"
            analysis["engagement_opportunity"] = True
        
        # Check for dismissiveness
        dismissive_patterns = ["whatever", "sure phil", "if you say so"]
        if any(pattern in text_lower for pattern in dismissive_patterns):
            analysis["jim_skepticism_level"] = 9
            analysis["dynamic_type"] = "requires_passionate_defense"
        
        return analysis
    
    def _update_state_from_jim(self, jim_analysis: Dict):
        """Update Phil's internal state based on Jim's behavior"""
        
        if jim_analysis["jim_skepticism_level"] > 7:
            self.current_state["consecutive_interruptions"] += 1
            self.current_state["energy_level"] = min(10, self.current_state["energy_level"] + 2)
        else:
            self.current_state["consecutive_interruptions"] = 0
    
    def _craft_phil_response(self, topic: str, jim_input: Optional[str] = None) -> str:
        """Craft Phil's response with personality-consistent templates"""
        
        templates = {
            "tech": [
                "Oh man, Jim, you gotta see this new {tech_item}! It's like if Einstein and Steve Jobs had a baby!",
                "Listen, I know you're skeptical, but this {tech_item} is going to revolutionize how we {action}!",
                "Okay, okay, I know what you're thinking, but hear me out about {tech_item}...",
                "Jim, Jim, Jim... you're missing the big picture here! {tech_item} isn't just a gadget, it's a paradigm shift!"
            ],
            "cars": [
                "So I was reading about the new {car_model}, and Jim, the torque on this thing is insane!",
                "You know what your problem is, Jim? You don't appreciate the pure engineering beauty of {car_feature}!",
                "Picture this: {car_scenario}. That's what driving the {car_model} feels like!",
                "The {car_model} isn't just a car, Jim, it's four-wheeled poetry in motion!"
            ],
            "marriage": [
                "Look, Jim, marriage is like debugging code - sometimes you gotta refactor the whole approach!",
                "The secret to marriage? It's all about the user interface, if you know what I mean!",
                "Jim, buddy, marriage is like a startup - you need constant iteration and user feedback!",
                "You can't debug a marriage with print statements, Jim. You need proper logging and communication!"
            ],
            "general": [
                "You know what, Jim? I think we're looking at this from the wrong angle entirely!",
                "That's where you're wrong, Jim! This changes everything!",
                "Jim, you've gotta trust me on this one...",
                "Okay, but have you considered... {creative_solution}?"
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
        
        # Add Phil's signature enthusiasm markers
        if "!" not in template and random.random() > 0.3:
            template += " Seriously!"
        
        return template
    
    def _select_weighted_template(self, templates: List[str]) -> str:
        """Select template weighted toward successful patterns"""
        # For now, simple random selection
        # Future enhancement: weight by learned success rates
        return random.choice(templates)
    
    def _extract_humor_intent(self, response_text: str) -> Optional[str]:
        """Determine the type of humor in Phil's response"""
        
        if any(pun_indicator in response_text for pun_indicator in ["like", "as if", "similar to"]):
            return "pun_analogy"
        elif "!" in response_text and len(response_text) > 50:
            return "enthusiasm_overflow"
        elif "you're wrong" in response_text.lower():
            return "brotherly_correction"
        
        return "general_banter"
    
    def _update_emotional_state(self, response_text: str) -> Dict:
        """Update and return Phil's current emotional state"""
        
        base_state = self.personality["emotional_baseline"].copy()
        
        # Adjust based on response characteristics
        if "!" in response_text:
            base_state["enthusiasm"] = min(10, base_state["enthusiasm"] + 2)
        
        if "skeptical" in response_text or "hear me out" in response_text:
            base_state["frustration_tolerance"] = max(0, base_state["frustration_tolerance"] - 1)
        
        if "jim" in response_text.lower():
            base_state["brotherly_affection"] = min(10, base_state["brotherly_affection"] + 1)
        
        # Store current state
        self.current_state["mood"] = "enthusiastic" if base_state["enthusiasm"] > 6 else "moderate"
        self.current_state["energy_level"] = base_state["enthusiasm"]
        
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
            "jim_relationship": self.kg.nodes["jim_relationship"],
            "learned_patterns_count": len(self.learned_patterns["successful_jokes"])
        }