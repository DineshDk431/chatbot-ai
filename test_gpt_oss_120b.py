#!/usr/bin/env python3
"""
Test gpt-oss-120b Integration
"""

from smart_reply_system import SmartReplySystem

def test_gpt_oss_120b():
    print("🧪 Testing gpt-oss-120b Model Integration...")
    print("=" * 60)
    
    # Initialize SmartReplySystem
    print("\n1. Initializing SmartReplySystem...")
    smart_reply = SmartReplySystem(
        user_id="test_user",
        user_name="Test User",
        history_filename="test_history.json",
        prompt_style='enhanced'
    )
    
    # Test simple greeting with full matrimonial context
    print("\n2. Testing greeting message with gpt-oss-120b...")
    test_prompt = """
    You are an AI assistant for an Indian matrimonial chat platform. Generate 3 thoughtful, CONTEXTUALLY RELEVANT reply suggestions.
    
    MESSAGE TYPE: greeting
    CURRENT MESSAGE: "Hi"
    
    SENDER (who sent the message):
    - Name: Rahul, Age: 28, Location: Mumbai
    - Profession: Software Engineer
    - Interests: Technology, Cricket, Travel
    
    RECEIVER (who needs to reply):
    - Name: Priya, Age: 26, Location: Delhi
    - Profession: Teacher
    - Interests: Reading, Music, Cooking
    
    CONTEXT INSTRUCTION:
    The sender just sent a simple greeting: "Hi"
    Generate warm, welcoming responses that:
    1. Return the greeting warmly
    2. Ask an engaging question about their interests: Technology, Cricket
    3. Show interest in getting to know them better
    4. Reference something from their profile (location: Mumbai, profession: Software Engineer)
    
    MATRIMONIAL CONTEXT GUIDELINES:
    - This is for potential life partners getting to know each other
    - Focus on building genuine connection and compatibility
    - Be respectful, warm, and culturally appropriate for Indian context
    - Encourage meaningful dialogue about values, family, future goals
    - Show genuine interest in the person, not just polite responses
    
    RESPONSE REQUIREMENTS:
    1. DIRECTLY relevant to "Hi" - not generic responses
    2. Personalized using receiver's profile information
    3. Appropriate tone for matrimonial relationship building
    4. Encourage continued conversation
    5. Show genuine interest and warmth
    
    Generate 3 responses in JSON format:
    {"suggestions": ["specific relevant response 1", "specific relevant response 2", "specific relevant response 3"]}
    """
    
    try:
        response = smart_reply._get_llm_json_response(test_prompt, model="openai/gpt-oss-120b")
        print(f"\n✅ gpt-oss-120b Response:")
        print(f"   Model: openai/gpt-oss-120b")
        
        if response and response.get("suggestions"):
            suggestions = response["suggestions"]
            print(f"   Generated {len(suggestions)} suggestions:\n")
            for i, suggestion in enumerate(suggestions, 1):
                print(f"   {i}. {suggestion}")
        else:
            print("   ❌ No suggestions in response")
            
    except Exception as e:
        print(f"\n❌ Error: {e}")
    
    print("\n" + "=" * 60)
    print("✅ Test completed!")

if __name__ == "__main__":
    test_gpt_oss_120b()
