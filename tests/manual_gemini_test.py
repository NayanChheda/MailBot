"""
Manual test script to verify Gemini API connectivity and response.
"""
import sys
import os

# Add the project root to the python path so we can import src
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

import google.generativeai as genai
from src.config import GEMINI_API_KEY, GEMINI_MODEL
from src.utils import setup_logger

logger = setup_logger("manual_test")

def test_gemini():
    logger.info("Starting manual Gemini API test...")
    
    try:
        genai.configure(api_key=GEMINI_API_KEY)
        model = genai.GenerativeModel(GEMINI_MODEL)
        
        prompt = "Hello, are you working? Please reply with 'Yes, I am functioning correctly.'"
        logger.info(f"Sending prompt: {prompt}")
        
        response = model.generate_content(prompt)
        
        logger.info("Response received!")
        print("\n--- Gemini Response ---")
        print(response.text)
        print("-----------------------\n")
        logger.info("Test completed successfully.")
        
    except Exception as e:
        logger.error(f"Gemini test failed: {e}")
        
        logger.info("Attempting to list available models...")
        try:
            for m in genai.list_models():
                if 'generateContent' in m.supported_generation_methods:
                    print(m.name)
        except Exception as list_e:
            logger.error(f"Failed to list models: {list_e}")
            
        sys.exit(1)

if __name__ == "__main__":
    test_gemini()
