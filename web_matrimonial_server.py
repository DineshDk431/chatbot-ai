#!/usr/bin/env python3
"""
Web-based Matrimonial Chat Server
Modern localhost web interface for matrimonial conversations with AI assistance
"""
import asyncio
import json
import websockets
import threading
import uuid
import os
from datetime import datetime, timedelta
from typing import Dict, Any, List, Optional, Set
from dataclasses import dataclass, asdict
import numpy as np
from http.server import HTTPServer, SimpleHTTPRequestHandler
import webbrowser
from pathlib import Path
import sqlite3

try:
    from smart_reply_system import SmartReplySystem, RelevanceScorer, AdvancedKeyphraseExtractor
    from nltk.sentiment import SentimentIntensityAnalyzer 
    from sentence_transformers import SentenceTransformer 
    from groq import Groq  
    from dotenv import load_dotenv
    import spacy  
    
    load_dotenv()
    
    ADVANCED_AI_AVAILABLE = True
    print("✓ Advanced AI system with SmartReplySystem loaded")
except ImportError as e:
    print(f"⚠️ Advanced AI not available: {e}")
    ADVANCED_AI_AVAILABLE = False

@dataclass
class WebMatrimonialUser:
    """Enhanced user profile for web matrimonial platform"""
    user_id: str
    username: str
    age: int = 25
    location: str = ""
    profession: str = ""
    interests: List[str] = None
    looking_for: str = ""
    profile_image: str = "default.jpg"
    bio: str = ""
    education: str = ""
    family_type: str = ""
    is_online: bool = False
    last_seen: Optional[datetime] = None
    compatibility_scores: Dict[str, float] = None
    
    def __post_init__(self):
        if self.interests is None:
            self.interests = []
        if self.compatibility_scores is None:
            self.compatibility_scores = {}

@dataclass
class WebChatMessage:
    """Enhanced chat message for web interface"""
    message_id: str
    sender_id: str
    receiver_id: str
    content: str
    timestamp: datetime
    sentiment_score: float = 0.5
    engagement_score: float = 0.5
    ai_analyzed: bool = False
    topics: List[str] = None
    message_type: str = "text"  # text, ai_suggestion, system
    
    def __post_init__(self):
        if self.topics is None:
            self.topics = []

class WebMatrimonialAI:
    """Enhanced AI system for web matrimonial platform with SmartReplySystem integration"""
    
    def __init__(self, server_ref=None):
        self.server = server_ref  # Reference to server for accessing users
        self.users = {}  # Will be updated by server
        
        # Initialize Web Search for real-time information
        try:
            from web_search import WebSearchService
            self.web_search = WebSearchService()
        except Exception as e:
            print(f"⚠️ Web search initialization failed: {e}")
            self.web_search = None
        
        # Initialize trained SmartReplySystem for AI suggestions
        self.smart_reply_system = None
        try:
            print("🤖 Initializing Trained SmartReplySystem with gpt-oss-120b...")
            self.smart_reply_system = SmartReplySystem(
                user_id="matrimonial_ai",
                user_name="Matrimonial AI Assistant",
                history_filename="web_matrimonial_data/ai_history.json",
                prompt_style='enhanced'
            )
            print("✓ Trained SmartReplySystem loaded successfully")
        except Exception as e:
            print(f"⚠️ SmartReplySystem initialization failed: {e}")
            self.smart_reply_system = None
        
        # Initialize SmartReplySystem components
        groq_key = os.getenv("GROQ_API_KEY")
        if ADVANCED_AI_AVAILABLE and groq_key:
            try:
                print("🤖 Initializing Advanced AI Components...")
                self.sentence_model = SentenceTransformer('all-MiniLM-L6-v2')
                self.relevance_scorer = RelevanceScorer(self.sentence_model)
                self.keyphrase_extractor = AdvancedKeyphraseExtractor()
                self.sentiment_analyzer = SentimentIntensityAnalyzer()
                self.groq_client = Groq(api_key=groq_key)
                
                # Load spaCy model
                try:
                    self.nlp = spacy.load("en_core_web_sm")
                except OSError:
                    print("⚠️ SpaCy model not found, using basic analysis")
                    self.nlp = None
                
                print("✓ Advanced AI components initialized")
                self.advanced_mode = True
            except Exception as e:
                print(f"⚠️ Advanced AI initialization failed: {e}")
                self.advanced_mode = False
        else:
            self.advanced_mode = False
        
        # Conversation history for relevance scoring
        self.conversation_histories = {}
    
    def update_users(self, users_dict):
        """Update users dictionary reference"""
        self.users = users_dict
    
    def _determine_tone(self, text: str) -> str:
        """Determine the tone of a message"""
        text_lower = text.lower()
        
        # Professional indicators
        professional_words = ['appreciate', 'understand', 'respect', 'consider', 'regarding', 'pleased']
        if any(word in text_lower for word in professional_words):
            return 'professional'
        
        # Casual indicators
        casual_words = ['hey', 'yeah', 'cool', 'awesome', 'totally', 'lol', 'haha']
        if any(word in text_lower for word in casual_words):
            return 'casual'
        
        # Default to friendly
        return 'friendly'
        
        self.matrimonial_contexts = {
            "family_values": {
                "keywords": ["family", "parents", "siblings", "traditions", "values", "culture"],
                "responses": [
                    "Family is the foundation of life! What family traditions are most important to you?",
                    "I'd love to know more about your family values and how they shape your life.",
                    "Family bonds are precious. How close are you to your family members?"
                ]
            },
            "career_aspirations": {
                "keywords": ["career", "job", "work", "profession", "goals", "ambition"],
                "responses": [
                    "Career growth is important! What are your professional aspirations?",
                    "I'm curious about your career journey. What drives your professional passion?",
                    "Work-life balance matters. How do you manage your career goals?"
                ]
            },
            "lifestyle_preferences": {
                "keywords": ["lifestyle", "hobbies", "interests", "free time", "weekend"],
                "responses": [
                    "I'd love to know about your lifestyle and what makes you happy!",
                    "Your interests sound fascinating! How do you spend your free time?",
                    "Lifestyle compatibility is important. What does your ideal day look like?"
                ]
            },
            "future_plans": {
                "keywords": ["future", "dreams", "plans", "goals", "marriage", "life"],
                "responses": [
                    "Future planning shows maturity! What are your dreams and aspirations?",
                    "I'm interested in your life goals. How do you envision your future?",
                    "Shared dreams create strong bonds. What's most important for your future?"
                ]
            }
        }
        
        self.engagement_boosters = [
            "That's really interesting! Could you tell me more about that?",
            "I'd love to hear your thoughts on this. What's your perspective?",
            "That sounds wonderful! How did you get interested in that?",
            "I can relate to that experience. What has been most meaningful for you?",
            "That's a great point! Have you always felt that way about it?"
        ]
        
        # Initialize advanced AI if available
        if ADVANCED_AI_AVAILABLE:
            try:
                self.sentiment_analyzer = SentimentIntensityAnalyzer()
                print("✓ Sentiment analyzer ready")
            except:
                self.sentiment_analyzer = None
        else:
            self.sentiment_analyzer = None
    
    def calculate_engagement_score(self, content: str) -> float:
        """Calculate engagement score with matrimonial context"""
        score = 0.5  # Base score
        
        # Length analysis
        word_count = len(content.split())
        if word_count > 25:
            score += 0.25
        elif word_count > 15:
            score += 0.15
        elif word_count > 8:
            score += 0.1
        elif word_count < 3:
            score -= 0.3  # Heavy penalty for very short messages
        
        # Question bonus
        question_count = content.count("?")
        score += min(question_count * 0.15, 0.3)
        
        # Personal pronouns (shows engagement)
        personal_words = ["i", "me", "my", "myself", "you", "your", "we", "us", "our"]
        personal_count = sum(1 for word in content.lower().split() if word in personal_words)
        score += min(personal_count * 0.05, 0.2)
        
        # Matrimonial keywords bonus
        matrimonial_keywords = ["family", "future", "dreams", "goals", "values", "traditions", 
                               "marriage", "life", "career", "education", "culture"]
        matrimonial_count = sum(1 for word in matrimonial_keywords if word in content.lower())
        score += matrimonial_count * 0.1
        
        # Emotional words bonus
        emotional_words = ["love", "like", "enjoy", "excited", "happy", "passionate", 
                          "interested", "care", "important", "meaningful"]
        emotional_count = sum(1 for word in emotional_words if word in content.lower())
        score += emotional_count * 0.08
        
        return min(max(score, 0.0), 1.0)
    
    def comprehensive_message_analysis(self, content: str, sender_id: str, receiver_id: str) -> Dict[str, Any]:
        """OPTIMIZED: Fast message analysis (<150ms target)"""
        analysis_result = {
            'user_input': content,
            'timestamp': datetime.now().isoformat(),
            'sender_id': sender_id,
            'receiver_id': receiver_id
        }
        
        if self.advanced_mode:
            try:
                # 1. OPTIMIZED: Fast Key Phrase Extraction (skip if message too short)
                extracted = []
                if len(content.split()) >= 3:  # Only extract for messages with 3+ words
                    try:
                        key_phrases = self.keyphrase_extractor.extract_key_phrases(content, top_n=3)  # Reduced from 5 to 3
                        
                        # Fast extraction
                        for phrase in key_phrases[:3]:  # Limit to 3
                            if isinstance(phrase, dict):
                                phrase_text = phrase.get('phrase', '')
                            elif isinstance(phrase, tuple):
                                phrase_text = phrase[0]
                            else:
                                phrase_text = str(phrase)
                            
                            phrase_text = phrase_text.strip()
                            if phrase_text and len(phrase_text) > 2:
                                phrase_text = ' '.join(word.capitalize() for word in phrase_text.split())
                                extracted.append(phrase_text)
                    except Exception:
                        pass
                
                if not extracted:
                    # Fast fallback
                    extracted = self._fallback_keyphrases(content)[:3]  # Limit to 3
                
                analysis_result['key_phrases'] = extracted[:5]
                
                # 2. Sentiment Analysis
                sentiment_scores = self.sentiment_analyzer.polarity_scores(content)
                analysis_result['sentiment_label'] = self._get_sentiment_label(sentiment_scores['compound'])
                analysis_result['sentiment_score'] = (sentiment_scores['compound'] + 1) / 2
                
                # 3. Emotion Detection (basic)
                analysis_result['emotion_detected'] = self._detect_emotion(content)
                
                # 4. Intent Detection
                analysis_result['intent_detected'] = self._detect_intent(content)
                
                # 5. Topic Detection
                analysis_result['topics_detected'] = self._detect_topics(content)
                
                # 6. Engagement Score
                analysis_result['engagement_score'] = self.calculate_engagement_score(content)
                analysis_result['engagement_level'] = self._get_engagement_level(analysis_result['engagement_score'])
                
                # 7. Relevance Score (based on conversation history)
                conv_key = f"{min(sender_id, receiver_id)}_{max(sender_id, receiver_id)}"
                history = self.conversation_histories.get(conv_key, [])
                analysis_result['relevance_score'] = self._calculate_relevance_score(analysis_result, history)
                
                # 8. Compatibility Context
                analysis_result['matrimonial_context'] = self._get_matrimonial_context(content)
                
                # Store in conversation history
                if conv_key not in self.conversation_histories:
                    self.conversation_histories[conv_key] = []
                self.conversation_histories[conv_key].append(analysis_result)
                
                # Keep only last 10 messages for relevance calculation
                if len(self.conversation_histories[conv_key]) > 10:
                    self.conversation_histories[conv_key] = self.conversation_histories[conv_key][-10:]
                
                # Calculate enhanced compatibility score
                sender_user = None
                receiver_user = None
                compatibility_score = 0.5
                
                # Get users from server reference if available
                if self.server and hasattr(self.server, 'users'):
                    sender_user = self.server.users.get(sender_id)
                    receiver_user = self.server.users.get(receiver_id)
                elif self.users:
                    sender_user = self.users.get(sender_id)
                    receiver_user = self.users.get(receiver_id)
                
                if sender_user and receiver_user:
                    compatibility_score = self.calculate_compatibility_score(sender_user, receiver_user, include_conversation_history=True)
                
                print(f"📊 Message Analysis - User: {sender_id}")
                print(f"   📝 Key Phrases: {', '.join(analysis_result['key_phrases'][:3]) if analysis_result['key_phrases'] else 'None'}")
                print(f"   😊 Sentiment: {analysis_result['sentiment_label']} ({analysis_result['sentiment_score']:.2f})")
                print(f"   🎭 Emotion: {analysis_result['emotion_detected']}")
                print(f"   🎯 Intent: {analysis_result['intent_detected']}")
                print(f"   📚 Topics: {', '.join(analysis_result['topics_detected'][:2])}")
                print(f"   💑 Compatibility: {compatibility_score:.2f} (Profile + Conversation + Relevance)")
                print(f"   🔗 Relevance: {analysis_result['relevance_score']:.2f}")
                print(f"   📈 Engagement: {analysis_result['engagement_level']} ({analysis_result['engagement_score']:.2f})")
                print(f"   💬 Context: {analysis_result['matrimonial_context']}")
                
            except Exception as e:
                print(f"⚠️ Advanced analysis error: {e}")
                # Fallback to basic analysis
                analysis_result.update(self._basic_analysis(content))
        else:
            # Basic analysis fallback
            analysis_result.update(self._basic_analysis(content))
        
        return analysis_result

    def _fallback_keyphrases(self, content: str) -> List[str]:
        content_lower = content.lower()
        tokens = [t for t in ''.join(ch if ch.isalnum() or ch.isspace() else ' ' for ch in content_lower).split() if len(t) > 2]
        # Simple frequency
        freq: Dict[str, int] = {}
        for t in tokens:
            freq[t] = freq.get(t, 0) + 1
        # Keep top words excluding very common pronouns
        stop = set(["the","and","for","you","with","have","that","this","your","from","are","was","were","will","about","into","after","before","they","them","their","ours","mine","hers","his","just","like","really","very","much","more","some"]) 
        candidates = [w for w,_ in sorted(freq.items(), key=lambda x: x[1], reverse=True) if w not in stop]
        return candidates[:5]
    
    def _basic_analysis(self, content: str) -> Dict[str, Any]:
        """Basic analysis fallback when advanced AI is not available"""
        return {
            'key_phrases': content.split()[:3],
            'sentiment_label': 'NEUTRAL',
            'sentiment_score': 0.5,
            'emotion_detected': 'neutral',
            'intent_detected': 'statement',
            'topics_detected': ['general'],
            'engagement_score': self.calculate_engagement_score(content),
            'engagement_level': self._get_engagement_level(self.calculate_engagement_score(content)),
            'relevance_score': 0.5,
            'matrimonial_context': 'general'
        }
    
    def _get_sentiment_label(self, compound_score: float) -> str:
        """Convert compound sentiment score to label"""
        if compound_score >= 0.05:
            return 'POSITIVE'
        elif compound_score <= -0.05:
            return 'NEGATIVE'
        else:
            return 'NEUTRAL'
    
    def _detect_emotion(self, content: str) -> str:
        """Basic emotion detection"""
        content_lower = content.lower()
        
        emotions = {
            'joy': ['happy', 'excited', 'wonderful', 'amazing', 'great', 'love'],
            'sadness': ['sad', 'disappointed', 'upset', 'down', 'depressed'],
            'anger': ['angry', 'mad', 'frustrated', 'annoyed', 'furious'],
            'fear': ['scared', 'afraid', 'worried', 'anxious', 'nervous'],
            'surprise': ['surprised', 'shocked', 'amazed', 'unexpected'],
            'love': ['love', 'adore', 'cherish', 'romantic', 'affection']
        }
        
        for emotion, keywords in emotions.items():
            if any(keyword in content_lower for keyword in keywords):
                return emotion
        
        return 'neutral'
    
    def _detect_intent(self, content: str) -> str:
        """Basic intent detection"""
        content_lower = content.lower()
        
        if '?' in content:
            return 'question'
        elif any(word in content_lower for word in ['please', 'can you', 'could you', 'would you']):
            return 'request'
        elif any(word in content_lower for word in ['thank', 'thanks', 'appreciate']):
            return 'appreciation'
        elif any(word in content_lower for word in ['sorry', 'apologize', 'my bad']):
            return 'apology'
        elif any(word in content_lower for word in ['agree', 'yes', 'exactly', 'right']):
            return 'agreement'
        elif any(word in content_lower for word in ['disagree', 'no', 'wrong', 'not really']):
            return 'disagreement'
        elif any(word in content_lower for word in ['think', 'believe', 'opinion', 'feel']):
            return 'opinion'
        else:
            return 'statement'
    
    def _detect_topics(self, content: str) -> List[str]:
        """Basic topic detection"""
        content_lower = content.lower()
        topics = []
        
        topic_keywords = {
            'family': ['family', 'parents', 'siblings', 'relatives', 'children'],
            'career': ['job', 'work', 'career', 'profession', 'office', 'business'],
            'education': ['study', 'school', 'college', 'university', 'degree', 'education'],
            'hobbies': ['hobby', 'interest', 'music', 'sports', 'reading', 'traveling'],
            'food': ['food', 'cooking', 'restaurant', 'eat', 'meal', 'cuisine'],
            'travel': ['travel', 'trip', 'vacation', 'visit', 'journey', 'tour'],
            'technology': ['technology', 'computer', 'software', 'internet', 'app'],
            'health': ['health', 'fitness', 'exercise', 'doctor', 'medical'],
            'culture': ['culture', 'tradition', 'festival', 'religion', 'custom'],
            'future': ['future', 'plan', 'goal', 'dream', 'aspiration', 'hope']
        }
        
        for topic, keywords in topic_keywords.items():
            if any(keyword in content_lower for keyword in keywords):
                topics.append(topic)
        
        return topics if topics else ['general']
    
    def _get_engagement_level(self, score: float) -> str:
        """Convert engagement score to level"""
        if score >= 0.7:
            return 'high'
        elif score >= 0.4:
            return 'medium'
        else:
            return 'low'
    
    def _calculate_relevance_score(self, current_analysis: Dict[str, Any], history: List[Dict]) -> float:
        """Calculate relevance score based on conversation history"""
        if not history or not self.advanced_mode:
            return 0.5
        
        try:
            # Simple relevance based on topic and keyword overlap
            current_topics = set(current_analysis.get('topics_detected', []))
            current_keywords = set(current_analysis.get('key_phrases', []))
            
            relevance_scores = []
            for past_msg in history[-3:]:  # Last 3 messages
                past_topics = set(past_msg.get('topics_detected', []))
                past_keywords = set(past_msg.get('key_phrases', []))
                
                topic_overlap = len(current_topics & past_topics) / max(len(current_topics | past_topics), 1)
                keyword_overlap = len(current_keywords & past_keywords) / max(len(current_keywords | past_keywords), 1)
                
                relevance_scores.append((topic_overlap + keyword_overlap) / 2)
            
            return sum(relevance_scores) / len(relevance_scores) if relevance_scores else 0.5
        except Exception as e:
            print(f"⚠️ Relevance calculation error: {e}")
            return 0.5
    
    def _get_matrimonial_context(self, content: str) -> str:
        """Determine matrimonial context of the message"""
        content_lower = content.lower()
        
        contexts = {
            'family_values': ['family', 'parents', 'values', 'tradition', 'culture'],
            'career_goals': ['career', 'job', 'work', 'profession', 'goals'],
            'lifestyle': ['lifestyle', 'hobbies', 'interests', 'free time'],
            'future_plans': ['future', 'marriage', 'plans', 'dreams', 'together'],
            'personal_traits': ['personality', 'character', 'nature', 'behavior'],
            'compatibility': ['compatible', 'match', 'similar', 'common', 'share']
        }
        
        for context, keywords in contexts.items():
            if any(keyword in content_lower for keyword in keywords):
                return context
        
        return 'general'
    
    def analyze_sentiment(self, content: str) -> float:
        """Analyze sentiment with fallback"""
        if self.sentiment_analyzer:
            try:
                scores = self.sentiment_analyzer.polarity_scores(content)
                return (scores['compound'] + 1) / 2  # Normalize to 0-1
            except:
                pass
        
        # Simple fallback sentiment analysis
        positive_words = ["good", "great", "wonderful", "amazing", "happy", "love", "like", 
                         "excited", "beautiful", "perfect", "excellent", "fantastic"]
        negative_words = ["bad", "terrible", "sad", "hate", "dislike", "awful", "horrible", 
                         "disappointed", "frustrated", "angry", "upset"]
        
        content_lower = content.lower()
        positive_count = sum(1 for word in positive_words if word in content_lower)
        negative_count = sum(1 for word in negative_words if word in content_lower)
        
        if positive_count > negative_count:
            return 0.7 + (positive_count * 0.05)
        elif negative_count > positive_count:
            return 0.3 - (negative_count * 0.05)
        else:
            return 0.5
    
    def calculate_compatibility_score(self, user1: WebMatrimonialUser, user2: WebMatrimonialUser, 
                                     include_conversation_history: bool = True) -> float:
        """Calculate enhanced compatibility between two users including conversation history"""
        score = 0.5  # Base compatibility
        
        # 1. Profile-based compatibility (40% weight)
        profile_score = 0.0
        
        # Age compatibility (closer ages = higher score)
        age_diff = abs(user1.age - user2.age)
        if age_diff <= 2:
            profile_score += 0.15
        elif age_diff <= 5:
            profile_score += 0.10
        elif age_diff > 10:
            profile_score -= 0.05
        
        # Location compatibility
        if user1.location and user2.location:
            if user1.location.lower() == user2.location.lower():
                profile_score += 0.12
            elif any(city in user2.location.lower() for city in user1.location.lower().split()):
                profile_score += 0.08
        
        # Interest alignment
        common_interests = set(user1.interests) & set(user2.interests)
        if common_interests:
            profile_score += min(len(common_interests) * 0.08, 0.15)
        
        # Education/profession compatibility
        if user1.profession and user2.profession:
            if user1.profession.lower() == user2.profession.lower():
                profile_score += 0.08
        
        score += profile_score
        
        # 2. Conversation history compatibility (30% weight)
        if include_conversation_history:
            conv_key = f"{min(user1.user_id, user2.user_id)}_{max(user1.user_id, user2.user_id)}"
            history = self.conversation_histories.get(conv_key, [])
            
            if history and len(history) >= 3:
                # Calculate average engagement from conversation
                avg_engagement = sum(msg.get('engagement_score', 0.5) for msg in history) / len(history)
                
                # Calculate average sentiment
                avg_sentiment = sum(msg.get('sentiment_score', 0.5) for msg in history) / len(history)
                
                # Calculate topic diversity (more diverse topics = better conversation)
                all_topics = set()
                for msg in history:
                    all_topics.update(msg.get('topics_detected', []))
                topic_diversity = min(len(all_topics) * 0.05, 0.15)
                
                # Conversation quality score
                conversation_score = (avg_engagement * 0.4 + avg_sentiment * 0.3 + topic_diversity * 0.3) * 0.3
                score += conversation_score
        
        # 3. Relevance score (30% weight) - how well they respond to each other
        if include_conversation_history:
            conv_key = f"{min(user1.user_id, user2.user_id)}_{max(user1.user_id, user2.user_id)}"
            history = self.conversation_histories.get(conv_key, [])
            
            if history and len(history) >= 2:
                # Calculate average relevance between consecutive messages
                relevance_scores = []
                for i in range(1, len(history)):
                    relevance_scores.append(history[i].get('relevance_score', 0.5))
                
                if relevance_scores:
                    avg_relevance = sum(relevance_scores) / len(relevance_scores)
                    score += avg_relevance * 0.3
        
        return min(max(score, 0.0), 1.0)
    
    def _detect_web_search_need(self, message: str, topics: List[str]) -> Optional[str]:
        """Detect if message needs web search for real-time information"""
        message_lower = message.lower()
        
        # Keywords that trigger web search
        search_triggers = {
            'places': ['place', 'places', 'location', 'where', 'city', 'country', 'destination'],
            'food': ['food', 'restaurant', 'cafe', 'eat', 'dining', 'cuisine', 'dish'],
            'tourist': ['tourist', 'tourism', 'visit', 'travel', 'sightseeing', 'attraction'],
            'news': ['news', 'latest', 'recent', 'current', 'today', 'happening'],
            'sports': ['sports', 'game', 'match', 'tournament', 'championship', 'cricket', 'football'],
            'events': ['event', 'festival', 'celebration', 'concert', 'show']
        }
        
        # Check if message contains search triggers
        for category, keywords in search_triggers.items():
            if any(keyword in message_lower for keyword in keywords):
                # Check if asking for suggestions/recommendations
                if any(word in message_lower for word in ['suggest', 'recommend', 'best', 'top', 'good', 'popular', 'famous']):
                    return message  # Return original message as search query
        
        # Check topics
        web_search_topics = ['travel', 'food', 'places', 'tourism', 'sports', 'news', 'events']
        if any(topic in web_search_topics for topic in topics):
            if any(word in message_lower for word in ['suggest', 'recommend', 'best', 'where']):
                return message
        
        return None
    
    def generate_groq_ai_suggestions(self, message: str, sender: WebMatrimonialUser, 
                                   receiver: WebMatrimonialUser, analysis: Dict[str, Any]) -> List[Dict[str, Any]]:
        """Generate AI suggestions with Serper API for real-time information"""
        
        # Check if web search is needed
        web_search_query = self._detect_web_search_need(message, analysis.get('topics_detected', []))
        web_search_results = None
        
        if web_search_query and hasattr(self, 'web_search') and self.web_search:
            try:
                print(f"🌐 Serper API triggered for: {web_search_query[:50]}...")
                web_search_results = self.web_search.search(web_search_query, num_results=3)
                if web_search_results:
                    print(f"✓ Found {len(web_search_results)} real-time results from web")
            except Exception as e:
                print(f"⚠️ Web search error: {e}")
        
        # Try using trained SmartReplySystem with gpt-oss-120b first (90% accuracy)
        if self.smart_reply_system:
            try:
                print("🎓 Using Trained SmartReplySystem (gpt-oss-120b) for AI suggestions...")
                
                # Build conversation context from persisted JSON
                conv_key = f"{min(sender.user_id, receiver.user_id)}_{max(sender.user_id, receiver.user_id)}"
                conversation_file = f"web_matrimonial_data/conversations/{conv_key}.json"
                conversation_history = []
                if os.path.exists(conversation_file):
                    try:
                        with open(conversation_file, 'r', encoding='utf-8') as f:
                            conv_data = json.load(f)
                        conversation_history = conv_data.get('messages', [])[-5:]
                    except Exception:
                        conversation_history = []
                
                # Build history context string
                history_context = ""
                if conversation_history:
                    history_context = "\n\nRecent Conversation History:\n"
                    for msg in conversation_history:
                        s_id = msg.get('sender_id')
                        s_name = sender.username if s_id == sender.user_id else receiver.username
                        text = msg.get('content') or msg.get('message') or ''
                        history_context += f"{s_name}: {text}\n"
                
                # Detect message type for better context
                message_lower = message.lower().strip()
                if message_lower in ['hi', 'hello', 'hey', 'hii', 'helo']:
                    message_type = "greeting"
                    context_instruction = f"""
                    The sender just sent a simple greeting: "{message}"
                    Generate warm, welcoming responses that:
                    1. Return the greeting warmly
                    2. Ask an engaging question about their interests: {', '.join(sender.interests[:2])}
                    3. Show interest in getting to know them better
                    4. Reference something from their profile (location: {sender.location}, profession: {sender.profession})
                    """
                elif message_lower in ['ok', 'okay', 'fine', 'hmm', 'yes', 'no', 'k']:
                    message_type = "short_response"
                    context_instruction = f"""
                    The sender gave a brief response: "{message}"
                    Generate responses that:
                    1. Acknowledge their response positively
                    2. Ask a follow-up question to continue the conversation
                    3. Reference their interests: {', '.join(sender.interests[:2])}
                    4. Show understanding and encourage them to share more
                    """
                elif '?' in message:
                    message_type = "question"
                    context_instruction = f"""
                    The sender asked a question: "{message}"
                    Generate responses that:
                    1. Answer their question thoughtfully
                    2. Share something relevant about yourself
                    3. Ask a related question back to continue the dialogue
                    4. Show genuine interest in the topic they brought up
                    """
                else:
                    message_type = "statement"
                    context_instruction = f"""
                    The sender made a statement: "{message}"
                    Generate responses that:
                    1. Acknowledge what they said with interest
                    2. Share a related thought or experience
                    3. Ask a follow-up question to deepen the conversation
                    4. Show that you're actively listening and engaged
                    """
                
                # Create enhanced matrimonial context prompt for gpt-oss-120b
                matrimonial_prompt = f"""
                You are an AI assistant for an Indian matrimonial chat platform. Generate 3 thoughtful, CONTEXTUALLY RELEVANT reply suggestions.
                
                MESSAGE TYPE: {message_type}
                CURRENT MESSAGE: "{message}"
                
                SENDER (who sent the message):
                - Name: {sender.username}, Age: {sender.age}, Location: {sender.location}
                - Profession: {sender.profession}
                - Interests: {', '.join(sender.interests)}
                
                RECEIVER (who needs to reply):
                - Name: {receiver.username}, Age: {receiver.age}, Location: {receiver.location}
                - Profession: {receiver.profession}
                - Interests: {', '.join(receiver.interests)}
                
                {history_context}
                
                CONTEXT INSTRUCTION:
                {context_instruction}
                
                Message Analysis:
                - Sentiment: {analysis.get('sentiment_label', 'NEUTRAL')} ({analysis.get('sentiment_score', 0.5):.2f})
                - Engagement Level: {analysis.get('engagement_level', 'medium')} ({analysis.get('engagement_score', 0.5):.2f})
                
                MATRIMONIAL CONTEXT GUIDELINES:
                - This is for potential life partners getting to know each other
                - Focus on building genuine connection and compatibility
                - Be respectful, warm, and culturally appropriate for Indian context
                - Encourage meaningful dialogue about values, family, future goals
                - Show genuine interest in the person, not just polite responses
                
                RESPONSE REQUIREMENTS:
                1. DIRECTLY relevant to "{message}" - not generic responses
                2. Personalized using receiver's profile information
                3. Appropriate tone for matrimonial relationship building
                4. Encourage continued conversation
                5. Show genuine interest and warmth
                
                Generate 3 responses in JSON format:
                {{"suggestions": ["specific relevant response 1", "specific relevant response 2", "specific relevant response 3"]}}
                """
                
                # Use gpt-oss-120b model via SmartReplySystem
                response = self.smart_reply_system._get_llm_json_response(matrimonial_prompt, model="openai/gpt-oss-120b")
                
                if response and response.get("suggestions"):
                    trained_suggestions = response["suggestions"]
                    
                    # Format suggestions for matrimonial context
                    formatted_suggestions = []
                    for i, suggestion_text in enumerate(trained_suggestions[:3]):
                        formatted_suggestions.append({
                            "id": f"gpt_oss_120b_{i}",
                            "text": suggestion_text,
                            "reasoning": f"Generated by gpt-oss-120b for {message_type}",
                            "tone": self._determine_tone(suggestion_text),
                            "engagement_potential": analysis.get('engagement_score', 0.7),
                            "source": "gpt-oss-120b"
                        })
                    
                    print(f"✅ gpt-oss-120b generated {len(formatted_suggestions)} contextual suggestions")
                    return formatted_suggestions
                    
            except Exception as e:
                print(f"⚠️ gpt-oss-120b error: {e}, falling back to llama-3.1...")
        
        # Fallback to GROQ API
        groq_key = os.getenv("GROQ_API_KEY")
        if not self.advanced_mode or not groq_key:
            return self.generate_ai_suggestions(message, sender, receiver, analysis.get('engagement_score', 0.5))
        
        try:
            # Build conversation context from persisted JSON (aligns with server's conv_key)
            conv_key = f"{min(sender.user_id, receiver.user_id)}_{max(sender.user_id, receiver.user_id)}"
            conversation_file = f"web_matrimonial_data/conversations/{conv_key}.json"
            conversation_history = []
            if os.path.exists(conversation_file):
                try:
                    with open(conversation_file, 'r', encoding='utf-8') as f:
                        conv_data = json.load(f)
                    conversation_history = conv_data.get('messages', [])[-5:]
                except Exception:
                    conversation_history = []
            # Build conversation context
            history_context = ""
            if conversation_history:
                history_context = "\n\nRecent Conversation History:\n"
                for msg in conversation_history:
                    s_id = msg.get('sender_id')
                    s_name = sender.username if s_id == sender.user_id else receiver.username
                    text = msg.get('content') or msg.get('message') or ''
                    history_context += f"{s_name}: {text}\n"
            
            # Enhanced context for GROQ
            context = f"""
            You are an AI assistant for an Indian matrimonial chat platform. Generate 3 thoughtful reply suggestions that are DIRECTLY relevant to the conversation context.
            
            CURRENT MESSAGE TO RESPOND TO: "{message}"
            
            Sender Profile (who sent the message): {sender.username}, {sender.age} years, {sender.location}, {sender.profession}
            Sender Interests: {', '.join(sender.interests)}
            
            Receiver Profile (who needs to reply): {receiver.username}, {receiver.age} years, {receiver.location}, {receiver.profession}  
            Receiver Interests: {', '.join(receiver.interests)}
            
            {history_context}
            
            Message Analysis:
            - Sentiment: {analysis.get('sentiment_label', 'NEUTRAL')} ({analysis.get('sentiment_score', 0.5):.2f})
            - Emotion: {analysis.get('emotion_detected', 'neutral')}
            - Intent: {analysis.get('intent_detected', 'statement')}
            - Topics: {', '.join(analysis.get('topics_detected', ['general']))}
            - Engagement Level: {analysis.get('engagement_level', 'medium')} ({analysis.get('engagement_score', 0.5):.2f})
            - Context: {analysis.get('matrimonial_context', 'general')}
            
            IMPORTANT GUIDELINES FOR MATRIMONIAL RELATIONSHIP BUILDING:
            
            1. For SHORT messages like "ok fine", "hmm", "yes", "no", "hi" - suggest responses that:
               - Warmly acknowledge their response
               - Ask a thoughtful follow-up question about their interests, family values, or future aspirations
               - Show genuine interest in building a meaningful connection
               - Reference their profile interests to personalize the conversation
            
            2. Reference conversation history to maintain natural flow and avoid repetition
            
            3. Match communication style:
               - CASUAL: Warm, friendly, conversational (for comfortable ongoing chats)
               - FRIENDLY: Respectful yet warm, showing genuine interest (for building connection)
               - PROFESSIONAL: Polite, thoughtful, mature (for initial conversations or serious topics)
            
            4. For matrimonial context, focus on compatibility factors:
               - Family values and traditions
               - Life goals and future plans
               - Career aspirations and work-life balance
               - Hobbies and lifestyle preferences
               - Personal values and beliefs
            
            5. If sender seems disinterested, re-engage by:
               - Asking about their passions from their profile ({', '.join(receiver.interests[:2])})
               - Sharing something relatable about yourself
               - Finding common ground (both from {sender.location} area, similar interests, etc.)
            
            6. Personalize using receiver's profile:
               - Age: {receiver.age}, Location: {receiver.location}
               - Profession: {receiver.profession}
               - Interests: {', '.join(receiver.interests)}
            
            Generate 3 contextually appropriate, relationship-focused responses that:
            - DIRECTLY and RELEVANTLY respond to "{message}"
            - Consider the full conversation history and context
            - Match the receiver's personality, interests, and communication style
            - Are culturally appropriate for Indian matrimonial context
            - Encourage meaningful dialogue about compatibility and life partnership
            - Help build genuine emotional connection and trust
            
            Format as JSON array: [{{"text": "complete response text", "reasoning": "why this response works for relationship building", "tone": "casual/friendly/professional", "engagement_potential": 0.7-0.9}}]
            """
            
            if not getattr(self, 'groq_client', None):
                try:
                    self.groq_client = Groq(api_key=groq_key)
                except Exception:
                    return self.generate_ai_suggestions(message, sender, receiver, analysis.get('engagement_score', 0.5))
            response = self.groq_client.chat.completions.create(
                messages=[{"role": "user", "content": context}],
                model="llama-3.1-8b-instant",
                temperature=0.7,
                max_tokens=1000
            )
            
            # Parse GROQ response
            groq_content = response.choices[0].message.content
            
            # Try to extract JSON from response
            import re
            json_match = re.search(r'\[.*\]', groq_content, re.DOTALL)
            if json_match:
                suggestions_data = json.loads(json_match.group())
                
                suggestions = []
                for i, suggestion in enumerate(suggestions_data[:3]):
                    suggestions.append({
                        "id": f"groq_suggestion_{i}",
                        "text": suggestion.get('text', ''),
                        "reasoning": suggestion.get('reasoning', 'AI-generated response'),
                        "tone": suggestion.get('tone', 'friendly'),
                        "engagement_potential": suggestion.get('engagement_potential', 0.7),
                        "compatibility_boost": self.calculate_compatibility_score(sender, receiver) * 0.1,
                        "suggestion_type": "groq_ai",
                        "source": "GROQ_API"
                    })
                
                print(f"🤖 GROQ AI generated {len(suggestions)} suggestions")
                return suggestions
            
        except Exception as e:
            print(f"⚠️ GROQ API error: {e}")
        
        # Fallback to basic suggestions
        return self.generate_ai_suggestions(message, sender, receiver, analysis.get('engagement_score', 0.5))
    
    def generate_ai_suggestions(self, message: str, sender: WebMatrimonialUser, 
                              receiver: WebMatrimonialUser, engagement_score: float) -> List[Dict[str, Any]]:
        """Generate AI suggestions based on context and compatibility (fallback method)"""
        suggestions = []
        
        # Always provide suggestions for matrimonial context
        compatibility_score = self.calculate_compatibility_score(sender, receiver)
        
        # Low engagement suggestions
        if engagement_score < 0.4:
            for i, booster in enumerate(self.engagement_boosters[:3]):
                suggestions.append({
                    "id": f"engagement_{i}",
                    "text": booster,
                    "reasoning": "Encourages deeper conversation and better engagement",
                    "tone": "encouraging",
                    "engagement_potential": 0.8,
                    "compatibility_boost": compatibility_score * 0.1,
                    "suggestion_type": "engagement_booster"
                })
        
        # Context-based suggestions
        message_lower = message.lower()
        for context, data in self.matrimonial_contexts.items():
            if any(keyword in message_lower for keyword in data["keywords"]):
                for i, response in enumerate(data["responses"][:2]):
                    suggestions.append({
                        "id": f"context_{context}_{i}",
                        "text": response,
                        "reasoning": f"Continues the conversation about {context.replace('_', ' ')}",
                        "tone": "interested",
                        "engagement_potential": 0.7,
                        "compatibility_boost": compatibility_score * 0.15,
                        "suggestion_type": "contextual"
                    })
                break
        
        # Compatibility-based suggestions
        if compatibility_score > 0.6:
            common_interests = set(sender.interests) & set(receiver.interests)
            if common_interests:
                interest = list(common_interests)[0]
                suggestions.append({
                    "id": "compatibility_interest",
                    "text": f"I noticed we both enjoy {interest}! What got you interested in that?",
                    "reasoning": "Builds connection through shared interests",
                    "tone": "connecting",
                    "engagement_potential": 0.9,
                    "compatibility_boost": compatibility_score * 0.2,
                    "suggestion_type": "compatibility"
                })
            
            if sender.location == receiver.location:
                suggestions.append({
                    "id": "compatibility_location",
                    "text": f"It's wonderful that we're both from {sender.location}! Do you have favorite places there?",
                    "reasoning": "Connects through shared location and experiences",
                    "tone": "connecting",
                    "engagement_potential": 0.85,
                    "compatibility_boost": compatibility_score * 0.15,
                    "suggestion_type": "compatibility"
                })
        
        # Sort by engagement potential and compatibility boost
        suggestions.sort(key=lambda x: x["engagement_potential"] + x["compatibility_boost"], reverse=True)
        
        return suggestions[:5]  # Return top 5 suggestions

class WebMatrimonialChatServer:
    """WebSocket server for web-based matrimonial chat"""
    
    def __init__(self):
        self.clients: Dict[str, websockets.WebSocketServerProtocol] = {}
        self.users: Dict[str, WebMatrimonialUser] = {}
        self.user_connections: Dict[str, str] = {}  # user_id -> client_id
        self.conversations: Dict[str, List[WebChatMessage]] = {}
        self.ai_system = WebMatrimonialAI(server_ref=self)
        self._rate_get_suggestions: Dict[str, List[datetime]] = {}
        
        # Storage
        os.makedirs("web_matrimonial_data", exist_ok=True)
        self.users_file = "web_matrimonial_data/users.json"
        self.conversations_file = "web_matrimonial_data/conversations.json"
        self.db_path = "web_matrimonial_data/events.sqlite3"
        
        self._load_data()
        self._init_db()
        print("✓ Web matrimonial server initialized")
    
    def _load_data(self):
        """Load existing users and conversations"""
        try:
            if os.path.exists(self.users_file):
                with open(self.users_file, 'r', encoding='utf-8') as f:
                    users_data = json.load(f)
                    for user_id, data in users_data.items():
                        # Convert datetime strings back to datetime objects
                        if data.get('last_seen'):
                            data['last_seen'] = datetime.fromisoformat(data['last_seen'])
                        self.users[user_id] = WebMatrimonialUser(**data)
                print(f"✓ Loaded {len(self.users)} users")
        except Exception as e:
            print(f"⚠️ Error loading users: {e}")
    
    def _save_data(self):
        """Save users and conversations"""
        try:
            users_data = {}
            for user_id, user in self.users.items():
                user_dict = asdict(user)
                # Convert datetime to string for JSON serialization
                if user_dict.get('last_seen'):
                    user_dict['last_seen'] = user.last_seen.isoformat()
                users_data[user_id] = user_dict
            
            with open(self.users_file, 'w', encoding='utf-8') as f:
                json.dump(users_data, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️ Error saving data: {e}")
    
    async def register_user(self, websocket, user_data: Dict[str, Any]):
        """Register a new user for web platform"""
        # Use provided user_id or generate new one
        user_id = user_data.get("user_id", str(uuid.uuid4()))
        client_id = str(uuid.uuid4())
        
        print(f"🔐 User login attempt - ID: {user_id}, Name: {user_data.get('username', 'Anonymous')}")
        
        user = WebMatrimonialUser(
            user_id=user_id,
            username=user_data.get("username", "Anonymous"),
            age=user_data.get("age", 25),
            location=user_data.get("location", ""),
            profession=user_data.get("profession", ""),
            interests=user_data.get("interests", []),
            looking_for=user_data.get("looking_for", ""),
            bio=user_data.get("bio", ""),
            education=user_data.get("education", ""),
            family_type=user_data.get("family_type", ""),
            is_online=True,
            last_seen=datetime.now()
        )
        
        # Store user and connection
        self.users[user_id] = user
        self.clients[client_id] = websocket
        self.user_connections[user_id] = client_id
        
        # Update AI system with latest users
        self.ai_system.update_users(self.users)
        
        # Calculate compatibility with existing users
        for other_user_id, other_user in self.users.items():
            if other_user_id != user_id and other_user.is_online:
                compatibility = self.ai_system.calculate_compatibility_score(user, other_user)
                user.compatibility_scores[other_user_id] = compatibility
                other_user.compatibility_scores[user_id] = compatibility
        
        self._save_data()
        await self._broadcast_user_status(user_id, "online")
        
        print(f"✓ User {user.username} registered and connected")
        return user_id, client_id
    
    async def handle_message(self, sender_id: str, receiver_id: str, content: str):
        """Handle incoming message with optimized fast analysis"""
        message_id = str(uuid.uuid4())
        
        # Fast AI analysis (optimized for <150ms)
        import time
        start_time = time.time()
        analysis = self.ai_system.comprehensive_message_analysis(content, sender_id, receiver_id)
        analysis_time = (time.time() - start_time) * 1000
        print(f"⚡ Analysis completed in {analysis_time:.0f}ms")
        
        # Create enhanced message
        message = WebChatMessage(
            message_id=message_id,
            sender_id=sender_id,
            receiver_id=receiver_id,
            content=content,
            timestamp=datetime.now(),
            sentiment_score=analysis['sentiment_score'],
            engagement_score=analysis['engagement_score'],
            ai_analyzed=True,
            topics=analysis['topics_detected']
        )
        
        # Store message in memory
        conv_key = f"{min(sender_id, receiver_id)}_{max(sender_id, receiver_id)}"
        if conv_key not in self.conversations:
            self.conversations[conv_key] = []
        self.conversations[conv_key].append(message)
        # Log to SQLite
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO message_events (conversation_key, message_id, sender_id, receiver_id, content, sentiment, engagement, created_at) VALUES (?,?,?,?,?,?,?,?)",
                (
                    conv_key,
                    message.message_id,
                    message.sender_id,
                    message.receiver_id,
                    message.content,
                    message.sentiment_score,
                    message.engagement_score,
                    datetime.now().isoformat()
                )
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
        
        # Save conversation to JSON file for RLHF learning
        await self._save_conversation_to_json(conv_key, message, analysis)
        
        # Send message to receiver
        await self._send_to_user(receiver_id, {
            "type": "message",
            "message_id": message_id,
            "sender_id": sender_id,
            "sender_name": self.users[sender_id].username,
            "content": content,
            "timestamp": message.timestamp.isoformat(),
            "engagement_score": analysis['engagement_score'],
            "sentiment_score": analysis['sentiment_score'],
            "analysis": {
                "key_phrases": analysis['key_phrases'][:3],
                "emotion": analysis['emotion_detected'],
                "intent": analysis['intent_detected'],
                "topics": analysis['topics_detected'][:2],
                "engagement_level": analysis['engagement_level']
            }
        })
        
        # Send AI suggestions ONLY if engagement is LOW (< 0.4)
        if analysis['engagement_score'] < 0.4:
            print(f"⚠️ Low engagement detected ({analysis['engagement_score']:.2f}) - Sending AI suggestions")
            await self._send_ai_suggestions(receiver_id, sender_id, content, analysis)
        else:
            print(f"✅ Good engagement ({analysis['engagement_score']:.2f}) - No AI suggestions needed")
        
        # Send confirmation to sender with analysis
        await self._send_to_user(sender_id, {
            "type": "message_sent",
            "message_id": message_id,
            "engagement_score": analysis['engagement_score'],
            "sentiment_score": analysis['sentiment_score'],
            "timestamp": message.timestamp.isoformat(),
            "analysis_summary": {
                "engagement_level": analysis['engagement_level'],
                "sentiment": analysis['sentiment_label'],
                "topics": analysis['topics_detected'][:2]
            }
        })
    
    async def _save_conversation_to_json(self, conv_key: str, message: WebChatMessage, analysis: Dict[str, Any]):
        """Save conversation data to JSON file for RLHF learning"""
        try:
            # Create conversations directory
            os.makedirs("web_matrimonial_data/conversations", exist_ok=True)
            
            conversation_file = f"web_matrimonial_data/conversations/{conv_key}.json"
            
            # Load existing conversation or create new
            if os.path.exists(conversation_file):
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conversation_data = json.load(f)
            else:
                conversation_data = {
                    "conversation_id": conv_key,
                    "participants": [message.sender_id, message.receiver_id],
                    "created_at": datetime.now().isoformat(),
                    "messages": []
                }
            
            # Add new message with full analysis
            message_data = {
                "message_id": message.message_id,
                "sender_id": message.sender_id,
                "receiver_id": message.receiver_id,
                "content": message.content,
                "timestamp": message.timestamp.isoformat(),
                "analysis": analysis,
                "compatibility_score": self.users[message.receiver_id].compatibility_scores.get(message.sender_id, 0.5) if message.receiver_id in self.users else 0.5
            }
            
            conversation_data["messages"].append(message_data)
            conversation_data["last_updated"] = datetime.now().isoformat()
            conversation_data["total_messages"] = len(conversation_data["messages"])
            
            # Save updated conversation
            with open(conversation_file, 'w', encoding='utf-8') as f:
                json.dump(conversation_data, f, indent=2, ensure_ascii=False)
            
            print(f"💾 Conversation saved to {conversation_file}")
            
        except Exception as e:
            print(f"⚠️ Error saving conversation: {e}")
    
    async def _send_ai_suggestions(self, receiver_id: str, sender_id: str, 
                                 message_content: str, analysis: Dict[str, Any]):
        """Send AI suggestions to receiver using GROQ API"""
        if receiver_id not in self.users or sender_id not in self.users:
            return
        
        sender = self.users[sender_id]
        receiver = self.users[receiver_id]
        
        # Generate GROQ-powered AI suggestions
        suggestions = self.ai_system.generate_groq_ai_suggestions(
            message_content, sender, receiver, analysis
        )
        
        payload = {
            "type": "ai_suggestions",
            "sender_name": sender.username,
            "sender_id": sender_id,
            "message_content": message_content,
            "engagement_score": analysis['engagement_score'],
            "compatibility_score": receiver.compatibility_scores.get(sender_id, 0.5),
            "suggestions": suggestions,
            "matrimonial_context": True,
            "analysis_context": {
                "sentiment": analysis['sentiment_label'],
                "emotion": analysis['emotion_detected'],
                "intent": analysis['intent_detected'],
                "topics": analysis['topics_detected'][:2]
            },
            "timestamp": datetime.now().isoformat()
        }
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute(
                "INSERT INTO suggestion_events (user_id, partner_id, draft_text, suggestions_json, created_at) VALUES (?,?,?,?,?)",
                (receiver_id, sender_id, message_content, json.dumps(suggestions, ensure_ascii=False), datetime.now().isoformat())
            )
            conn.commit()
            conn.close()
        except Exception:
            pass
        await self._send_to_user(receiver_id, payload)
    
    async def _send_to_user(self, user_id: str, message: Dict[str, Any]):
        """Send message to specific user"""
        if user_id in self.user_connections:
            client_id = self.user_connections[user_id]
            if client_id in self.clients:
                try:
                    await self.clients[client_id].send(json.dumps(message, default=str))
                except Exception as e:
                    print(f"⚠️ Error sending to user {user_id}: {e}")
    
    async def _broadcast_user_status(self, user_id: str, status: str):
        """Broadcast user online/offline status"""
        if user_id not in self.users:
            return
        
        user = self.users[user_id]
        message = {
            "type": "user_status",
            "user_id": user_id,
            "username": user.username,
            "status": status,
            "user_profile": asdict(user) if status == "online" else None,
            "timestamp": datetime.now().isoformat()
        }
        
        # Send to all connected clients
        for client in self.clients.values():
            try:
                await client.send(json.dumps(message, default=str))
            except:
                pass
    
    async def handle_client(self, websocket):
        """Handle client WebSocket connection with improved error handling"""
        client_id = None
        user_id = None
        
        try:
            # Wait for authentication with timeout
            auth_message = await asyncio.wait_for(websocket.recv(), timeout=30.0)
            auth_data = json.loads(auth_message)
            
            if auth_data.get("type") == "register":
                user_id, client_id = await self.register_user(websocket, auth_data)
                
                await websocket.send(json.dumps({
                    "type": "registration_success",
                    "user_id": user_id,
                    "client_id": client_id,
                    "user_profile": asdict(self.users[user_id])
                }, default=str))
                
                # Send online users list
                online_users = []
                for uid, user in self.users.items():
                    if user.is_online and uid != user_id:
                        user_dict = asdict(user)
                        user_dict['compatibility_score'] = user.compatibility_scores.get(user_id, 0.5)
                        online_users.append(user_dict)
                
                await websocket.send(json.dumps({
                    "type": "online_users",
                    "users": online_users
                }, default=str))
                
                # Send conversation history for returning user
                await self._send_conversation_history(user_id, websocket)
                
                # Handle messages
                async for message in websocket:
                    try:
                        data = json.loads(message)
                        
                        if data.get("type") == "send_message":
                            recv_id = str(data.get("receiver_id")) if data.get("receiver_id") else None
                            content = str(data.get("content") or "").strip()
                            if recv_id and content:
                                await self.handle_message(user_id, recv_id, content)
                        elif data.get("type") == "get_suggestions":
                            # Handle live AI suggestion requests from draft input
                            await self.handle_get_suggestions(user_id, data)
                        elif data.get("type") == "get_online_users":
                            online_users = []
                            for uid, user in self.users.items():
                                if user.is_online and uid != user_id:
                                    user_dict = asdict(user)
                                    user_dict['compatibility_score'] = user.compatibility_scores.get(user_id, 0.5)
                                    online_users.append(user_dict)
                            
                            await websocket.send(json.dumps({
                                "type": "online_users",
                                "users": online_users
                            }, default=str))
                        
                        elif data.get("type") == "get_conversation":
                            # Get conversation history between two users
                            partner_id = data.get("partner_id")
                            if partner_id:
                                messages = await self.get_conversation_messages(user_id, partner_id, 50)
                                await websocket.send(json.dumps({
                                    "type": "conversation_messages",
                                    "partner_id": partner_id,
                                    "messages": messages
                                }, default=str))
                        
                        elif data.get("type") == "edit_message":
                            # Handle message editing
                            await self.handle_message_edit(
                                user_id,
                                data.get("message_id"),
                                data.get("new_content"),
                                data.get("receiver_id")
                            )
                        
                        elif data.get("type") == "delete_message":
                            # Handle message deletion
                            await self.handle_message_delete(
                                user_id,
                                data.get("message_id"),
                                data.get("receiver_id")
                            )
                        
                        elif data.get("type") == "update_profile":
                            # Handle profile updates
                            await self._handle_profile_update(user_id, data.get("profile_data", {}), websocket)
                        
                        elif data.get("type") == "suggestion_feedback":
                            await self.handle_suggestion_feedback(user_id, data)
                            
                    except json.JSONDecodeError:
                        await websocket.send(json.dumps({
                            "type": "error",
                            "message": "Invalid JSON format"
                        }))
            else:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "Registration required"
                }))
                
        except websockets.exceptions.ConnectionClosed:
            pass
        except Exception as e:
            print(f"⚠️ Client error: {e}")
        finally:
            # Cleanup
            if user_id and client_id:
                if user_id in self.users:
                    self.users[user_id].is_online = False
                    self.users[user_id].last_seen = datetime.now()
                
                if client_id in self.clients:
                    del self.clients[client_id]
                
                if user_id in self.user_connections:
                    del self.user_connections[user_id]
                
                await self._broadcast_user_status(user_id, "offline")
                self._save_data()
    
    async def _send_conversation_history(self, user_id: str, websocket):
        """Send conversation history to returning user"""
        try:
            conversations_dir = "web_matrimonial_data/conversations"
            if not os.path.exists(conversations_dir):
                return
            
            user_conversations = []
            
            # Find all conversations involving this user
            for filename in os.listdir(conversations_dir):
                if filename.endswith('.json'):
                    filepath = os.path.join(conversations_dir, filename)
                    
                    with open(filepath, 'r', encoding='utf-8') as f:
                        conv_data = json.load(f)
                    
                    if user_id in conv_data.get('participants', []):
                        # Get the other participant
                        other_participant = None
                        for participant in conv_data['participants']:
                            if participant != user_id and participant in self.users:
                                other_participant = self.users[participant]
                                break
                        
                        if other_participant:
                            # Get last few messages
                            recent_messages = conv_data['messages'][-10:] if conv_data['messages'] else []
                            
                            conversation_summary = {
                                'conversation_id': conv_data['conversation_id'],
                                'partner': {
                                    'user_id': other_participant.user_id,
                                    'username': other_participant.username,
                                    'age': other_participant.age,
                                    'location': other_participant.location,
                                    'profession': other_participant.profession,
                                    'is_online': other_participant.is_online
                                },
                                'last_message': conv_data['messages'][-1] if conv_data['messages'] else None,
                                'total_messages': conv_data['total_messages'],
                                'last_updated': conv_data['last_updated'],
                                'recent_messages': recent_messages
                            }
                            
                            user_conversations.append(conversation_summary)
            
            # Sort by last updated
            user_conversations.sort(key=lambda x: x['last_updated'], reverse=True)
            
            if user_conversations:
                await websocket.send(json.dumps({
                    "type": "conversation_history",
                    "conversations": user_conversations
                }, default=str))
                
                print(f"📜 Sent {len(user_conversations)} conversation histories to user {user_id}")
            
        except Exception as e:
            print(f"⚠️ Error sending conversation history: {e}")
    
    def _init_db(self):
        try:
            conn = sqlite3.connect(self.db_path)
            cur = conn.cursor()
            cur.execute("""
                CREATE TABLE IF NOT EXISTS message_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    conversation_key TEXT,
                    message_id TEXT,
                    sender_id TEXT,
                    receiver_id TEXT,
                    content TEXT,
                    sentiment REAL,
                    engagement REAL,
                    created_at TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS suggestion_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    partner_id TEXT,
                    draft_text TEXT,
                    suggestions_json TEXT,
                    created_at TEXT
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS feedback_events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id TEXT,
                    partner_id TEXT,
                    suggestion_id TEXT,
                    verdict TEXT,
                    suggestion_text TEXT,
                    created_at TEXT
                )
            """)
            conn.commit()
            conn.close()
            print("✓ SQLite initialized at", self.db_path)
        except Exception as e:
            print(f"⚠️ SQLite init error: {e}")
    
    async def handle_get_suggestions(self, requester_id: str, data: Dict[str, Any]):
        """Generate AI suggestions for a draft input using recent context and profiles"""
        try:
            partner_id = data.get("partner_id") or data.get("receiver_id")
            draft_text = data.get("draft_text") or data.get("content") or ""
            if not partner_id or not draft_text:
                return
            if requester_id not in self.users or partner_id not in self.users:
                return
            sender = self.users[partner_id]  # message to be replied to is from partner
            receiver = self.users[requester_id]  # requester will send the reply
            # Run analysis on the draft reply in context of the conversation
            analysis = self.ai_system.comprehensive_message_analysis(draft_text, requester_id, partner_id)
            # Prefer advanced GROQ suggestions if available
            suggestions = self.ai_system.generate_groq_ai_suggestions(
                draft_text, receiver, sender, analysis
            )
            # Send suggestions back to requester
            payload = {
                "type": "ai_suggestions",
                "sender_name": sender.username,
                "sender_id": partner_id,
                "message_content": draft_text,
                "engagement_score": analysis.get('engagement_score', 0.5),
                "compatibility_score": receiver.compatibility_scores.get(partner_id, 0.5),
                "suggestions": suggestions,
                "matrimonial_context": True,
                "analysis_context": {
                    "sentiment": analysis.get('sentiment_label', 'NEUTRAL'),
                    "emotion": analysis.get('emotion_detected', 'neutral'),
                    "intent": analysis.get('intent_detected', 'statement'),
                    "topics": analysis.get('topics_detected', ['general'])[:2]
                },
                "timestamp": datetime.now().isoformat()
            }
            try:
                conn = sqlite3.connect(self.db_path)
                cur = conn.cursor()
                cur.execute(
                    "INSERT INTO suggestion_events (user_id, partner_id, draft_text, suggestions_json, created_at) VALUES (?,?,?,?,?)",
                    (requester_id, partner_id, draft_text, json.dumps(suggestions, ensure_ascii=False), datetime.now().isoformat())
                )
                conn.commit()
                conn.close()
            except Exception:
                pass
            await self._send_to_user(requester_id, payload)
        except Exception as e:
            print(f"⚠️ Error in handle_get_suggestions: {e}")
    
    async def get_conversation_messages(self, user1_id: str, user2_id: str, limit: int = 50):
        """Get conversation messages between two users"""
        try:
            conv_key = f"{min(user1_id, user2_id)}_{max(user1_id, user2_id)}"
            conversation_file = f"web_matrimonial_data/conversations/{conv_key}.json"
            
            if os.path.exists(conversation_file):
                with open(conversation_file, 'r', encoding='utf-8') as f:
                    conv_data = json.load(f)
                
                messages = conv_data.get('messages', [])[-limit:]
                return messages
            
            return []
            
        except Exception as e:
            print(f"⚠️ Error getting conversation messages: {e}")
            return []
    
    async def _handle_profile_update(self, user_id: str, profile_data: Dict[str, Any], websocket):
        """Handle user profile updates"""
        try:
            if user_id not in self.users:
                await websocket.send(json.dumps({
                    "type": "error",
                    "message": "User not found"
                }))
                return
            
            user = self.users[user_id]
            
            # Update user profile
            if 'username' in profile_data:
                user.username = profile_data['username']
            if 'age' in profile_data:
                user.age = profile_data['age']
            if 'location' in profile_data:
                user.location = profile_data['location']
            if 'profession' in profile_data:
                user.profession = profile_data['profession']
            if 'interests' in profile_data:
                user.interests = profile_data['interests']
            if 'bio' in profile_data:
                user.bio = profile_data['bio']
            if 'education' in profile_data:
                user.education = profile_data['education']
            if 'family_type' in profile_data:
                user.family_type = profile_data['family_type']
            
            # Recalculate compatibility scores with all users
            for other_user_id, other_user in self.users.items():
                if other_user_id != user_id and other_user.is_online:
                    compatibility = self.ai_system.calculate_compatibility_score(user, other_user)
                    user.compatibility_scores[other_user_id] = compatibility
                    other_user.compatibility_scores[user_id] = compatibility
            
            # Save updated data
            self._save_data()
            
            # Send confirmation
            await websocket.send(json.dumps({
                "type": "profile_updated",
                "user_profile": asdict(user)
            }, default=str))
            
            # Broadcast updated profile to other users
            await self._broadcast_user_status(user_id, "profile_updated")
            
            print(f"✅ Profile updated for user {user.username}")
            
        except Exception as e:
            print(f"⚠️ Error updating profile: {e}")
            await websocket.send(json.dumps({
                "type": "error",
                "message": "Failed to update profile"
            }))
    
    async def handle_message_edit(self, user_id: str, message_id: str, new_content: str, receiver_id: str):
        """Handle message editing"""
        try:
            # Find the message in conversations
            conversation_key = f"{user_id}_{receiver_id}"
            reverse_key = f"{receiver_id}_{user_id}"
            
            conversation = None
            if conversation_key in self.conversations:
                conversation = self.conversations[conversation_key]
            elif reverse_key in self.conversations:
                conversation = self.conversations[reverse_key]
            
            if not conversation:
                print(f"⚠️ Conversation not found for message edit: {message_id}")
                return
            
            # Find and update the message
            message_found = False
            for message in conversation['messages']:
                if message.get('message_id') == message_id and message.get('sender_id') == user_id:
                    # Update message content
                    message['message'] = new_content
                    message['edited'] = True
                    message['edited_at'] = datetime.now().isoformat()
                    message_found = True
                    break
            
            if not message_found:
                print(f"⚠️ Message not found or user not authorized to edit: {message_id}")
                return
            
            # Save updated conversation
            self._save_conversation_data(conversation_key if conversation_key in self.conversations else reverse_key, conversation)
            
            # Notify both users about the edit
            edit_notification = {
                "type": "message_edited",
                "message_id": message_id,
                "new_content": new_content,
                "sender_id": user_id,
                "receiver_id": receiver_id,
                "edited_at": datetime.now().isoformat()
            }
            
            # Send to sender
            if user_id in self.user_connections:
                sender_client_id = self.user_connections[user_id]
                if sender_client_id in self.clients:
                    await self.clients[sender_client_id].send(json.dumps(edit_notification, default=str))
            
            # Send to receiver
            if receiver_id in self.user_connections:
                receiver_client_id = self.user_connections[receiver_id]
                if receiver_client_id in self.clients:
                    await self.clients[receiver_client_id].send(json.dumps(edit_notification, default=str))
            
            print(f"✓ Message {message_id} edited by {user_id}")
            
        except Exception as e:
            print(f"❌ Error editing message: {e}")
    
    async def handle_message_delete(self, user_id: str, message_id: str, receiver_id: str):
        """Handle message deletion"""
        try:
            # Find the message in conversations
            conversation_key = f"{user_id}_{receiver_id}"
            reverse_key = f"{receiver_id}_{user_id}"
            
            conversation = None
            if conversation_key in self.conversations:
                conversation = self.conversations[conversation_key]
            elif reverse_key in self.conversations:
                conversation = self.conversations[reverse_key]
            
            if not conversation:
                print(f"⚠️ Conversation not found for message delete: {message_id}")
                return
            
            # Find and mark message as deleted
            message_found = False
            for message in conversation['messages']:
                if message.get('message_id') == message_id and message.get('sender_id') == user_id:
                    # Mark as deleted instead of removing
                    message['deleted'] = True
                    message['deleted_at'] = datetime.now().isoformat()
                    message['message'] = "[Message deleted]"
                    message_found = True
                    break
            
            if not message_found:
                print(f"⚠️ Message not found or user not authorized to delete: {message_id}")
                return
            
            # Save updated conversation
            self._save_conversation_data(conversation_key if conversation_key in self.conversations else reverse_key, conversation)
            
            # Notify both users about the deletion
            delete_notification = {
                "type": "message_deleted",
                "message_id": message_id,
                "sender_id": user_id,
                "receiver_id": receiver_id,
                "deleted_at": datetime.now().isoformat()
            }
            
            # Send to sender
            if user_id in self.user_connections:
                sender_client_id = self.user_connections[user_id]
                if sender_client_id in self.clients:
                    await self.clients[sender_client_id].send(json.dumps(delete_notification, default=str))
            
            # Send to receiver
            if receiver_id in self.user_connections:
                receiver_client_id = self.user_connections[receiver_id]
                if receiver_client_id in self.clients:
                    await self.clients[receiver_client_id].send(json.dumps(delete_notification, default=str))
            
            print(f"✓ Message {message_id} deleted by {user_id}")
            
        except Exception as e:
            print(f"❌ Error deleting message: {e}")
    
    def _save_conversation_data(self, conversation_key: str, conversation_data: Dict):
        """Save conversation data to JSON file"""
        try:
            # Ensure conversations directory exists
            conversations_dir = Path("web_matrimonial_data/conversations")
            conversations_dir.mkdir(parents=True, exist_ok=True)
            
            # Save to JSON file
            file_path = conversations_dir / f"{conversation_key}.json"
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump(conversation_data, f, indent=2, default=str, ensure_ascii=False)
                
        except Exception as e:
            print(f"⚠️ Error saving conversation data: {e}")

class WebServer:
    """HTTP server for serving web interface"""
    
    def __init__(self, port=8080):
        self.port = port
        self.server = None
    
    def start(self):
        """Start the web server"""
        try:
            web_dir = Path(__file__).parent / "web"
            if web_dir.exists():
                os.chdir(web_dir)
            
            self.server = HTTPServer(('localhost', self.port), SimpleHTTPRequestHandler)
            print(f"✓ Web server started on http://localhost:{self.port}")
            webbrowser.open(f'http://localhost:{self.port}') 
            self.server.serve_forever()
        except Exception as e:
            print(f"⚠️ Web server error: {e}")

async def start_websocket_server():
    """Start the WebSocket server with improved error handling"""
    server = WebMatrimonialChatServer()
    
    print("🚀 Starting Web Matrimonial Chat Server...")
    ports_to_try = [8765, 8766, 8767, 8768, 8769]
    
    for port in ports_to_try:
        try:
            print(f"📡 Starting WebSocket server on ws://localhost:{port}")
            
            # Configure WebSocket server with better settings
            async with websockets.serve(
                server.handle_client, 
                "localhost", 
                port,
                ping_interval=20,  # Send ping every 20 seconds
                ping_timeout=10,   # Wait 10 seconds for pong
                close_timeout=10,  # Wait 10 seconds for close
                max_size=10 * 1024 * 1024,  # 10MB max message size
                compression=None   # Disable compression for speed
            ):
                print(f"✅ WebSocket server running on ws://localhost:{port}")
                print("💑 Ready for matrimonial conversations with AI assistance")
                print(f"🔗 Connect at: ws://localhost:{port}")
                await asyncio.Future()  # Run forever
                
        except OSError as e:
            if e.errno == 10048:  # Port already in use
                print(f"⚠️ Port {port} is busy, trying next port...")
                continue
            else:
                print(f"❌ Server error on port {port}: {e}")
                continue
        except Exception as e:
            print(f"❌ Unexpected error on port {port}: {e}")
            import traceback
            traceback.print_exc()
            continue
    
    print("❌ Could not start WebSocket server on any available port!")

def main():
    """Main entry point"""
    print("🌐 WEB MATRIMONIAL CHAT SYSTEM")
    print("=" * 40)
    web_server = WebServer(8080)
    web_thread = threading.Thread(target=web_server.start, daemon=True)
    web_thread.start()
    try:
        asyncio.run(start_websocket_server())
    except KeyboardInterrupt:
        print("\n👋 Web Matrimonial Chat Server stopped!")

if __name__ == "__main__":
    main()