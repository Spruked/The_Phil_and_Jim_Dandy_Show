# dandy_communication_layer.py
from skg_data.phil.phil_dandy_skg import PhilDandySKG
from skg_data.jim.jim_dandy_skg import JimDandySKG
from datetime import datetime
import networkx as nx
from typing import Dict, List, Optional

class DandyCommunicationLayer:
    def __init__(self, phil_skg: PhilDandySKG, jim_skg: JimDandySKG):
        self.phil = phil_skg
        self.jim = jim_skg
        self.conversation_history = []
        self.banter_evolution = nx.DiGraph()
        
    def orchestrate_banter(self, episode_script: Dict, audience_feedback: Optional[List] = None, line_callback=None) -> List[Dict]:
        """Orchestrate the brotherly banter for an episode"""
        conversation = []
        topics = episode_script.get("topics", ["tech", "cars", "marriage"])
        
        for topic in topics:
            # Generate multi-turn banter on topic
            topic_conversation = self._generate_topic_banter(topic, episode_script, line_callback)
            conversation.extend(topic_conversation)
            
            # Learn from this topic segment
            self._learn_from_segment(topic_conversation, audience_feedback)
            
        return conversation
    
    def _generate_topic_banter(self, topic: str, script: Dict, line_callback=None) -> List[Dict]:
        """Generate natural back-and-forth on a topic"""
        exchanges = []
        context = {"current_topic": topic, "script_points": script.get("key_points", [])}
        
        # Opening - Phil usually starts excited
        phil_response = self.phil.generate_response(context)
        exchange = {
            "speaker": "Phil",
            "text": phil_response["text"],
            "emotional_state": phil_response["emotional_state"],
            "timestamp": datetime.now().isoformat()
        }
        exchanges.append(exchange)
        if line_callback:
            line_callback(exchange)
        
        # Jim responds with skepticism
        jim_response = self.jim.generate_response(context, phil_response["text"])
        exchange = {
            "speaker": "Jim", 
            "text": jim_response["text"],
            "emotional_state": jim_response["emotional_state"],
            "brotherly_dynamic": jim_response["brotherly_dynamic"],
            "timestamp": datetime.now().isoformat()
        }
        exchanges.append(exchange)
        if line_callback:
            line_callback(exchange)
        
        # Continue the back-and-forth (2-3 more exchanges)
        for i in range(2):
            phil_followup = self.phil.generate_response(context, jim_response["text"])
            exchange = {
                "speaker": "Phil",
                "text": phil_followup["text"],
                "emotional_state": phil_followup["emotional_state"],
                "timestamp": datetime.now().isoformat()
            }
            exchanges.append(exchange)
            if line_callback:
                line_callback(exchange)
            
            jim_followup = self.jim.generate_response(context, phil_followup["text"])
            exchange = {
                "speaker": "Jim",
                "text": jim_followup["text"], 
                "emotional_state": jim_followup["emotional_state"],
                "timestamp": datetime.now().isoformat()
            }
            exchanges.append(exchange)
            if line_callback:
                line_callback(exchange)
            
            # Check if we need to de-escalate
            if self._needs_de_escalation(exchanges):
                break
                
        return exchanges
    
    def _needs_de_escalation(self, exchanges: List[Dict]) -> bool:
        """Check if the conversation needs to de-escalate"""
        if len(exchanges) > 6:  # Too long
            return True
        # Check for high frustration
        for exchange in exchanges[-2:]:
            if exchange.get("emotional_state", {}).get("frustration", 0) > 3:
                return True
        return False
    
    def _learn_from_segment(self, conversation: List[Dict], audience_feedback: Optional[List]):
        """Learn what banter patterns work well"""
        if not audience_feedback:
            return
            
        # Analyze successful patterns
        positive_feedback = [f for f in audience_feedback if f.get("response") == "positive"]
        
        for feedback in positive_feedback:
            timestamp = feedback.get("timestamp")
            # Find the exchange that generated this feedback
            relevant_exchange = next((e for e in conversation if e["timestamp"] == timestamp), None)
            
            if relevant_exchange:
                # Store the successful pattern
                pattern = {
                    "speaker": relevant_exchange["speaker"],
                    "topic": feedback.get("topic"),
                    "humor_style": self._extract_humor_pattern(relevant_exchange["text"]),
                    "audience_score": feedback.get("score", 0)
                }
                
                # Update both SKGs with the successful pattern
                self.phil.learn_from_interaction({"pattern": pattern, "success": True})
                self.jim.learn_from_interaction({"pattern": pattern, "success": True})
    
    def _extract_humor_pattern(self, text: str) -> str:
        """Extract humor pattern from text"""
        if "!" in text and "?" in text:
            return "exclamation_question"
        elif "!" in text:
            return "enthusiastic"
        elif "?" in text:
            return "skeptical"
        else:
            return "neutral"