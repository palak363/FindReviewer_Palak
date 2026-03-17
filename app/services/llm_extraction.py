# app/services/llm_extraction.py

import os
import json
import openai
from dotenv import load_dotenv
from openai.error import OpenAIError

load_dotenv()


openai.api_key = os.getenv("OPENROUTER_API_KEY")
openai.api_base = "https://openrouter.ai/api/v1"

def extract_paper_info_from_text(text: str) -> dict:
    """
    Improved version with better prompt engineering and error handling
    """
    system_message = {
        "role": "system",
        "content": (
            "You are a research paper analysis assistant specialized in CHI conference papers. "
            "Analyze the provided paper text and extract the following:\n\n"
            "1. Title — The title of the paper.\n"
            "2. Data collection methods — List how the authors gathered data (e.g., surveys, interviews, scraping, sensors, datasets, crowdwork).\n"
            "3. Data analysis methods — List how the authors analyzed the data (e.g., qualitative coding, machine learning, clustering, statistical tests, NLP techniques).\n"
            "4. Research domain ((primary application field + technical domain)) — Identify all relevant domains this paper contributes to. Use precise domain terms (e.g., Human-Centered Computing, Cultural Heritage, NLP, IR, DL, Accessibility, Social Computing, etc.). Multiple domains may apply.\n\n"
            "5. Author names — List ALL the authors' names.\n\n"
            
            "Respond STRICTLY in the following JSON format:\n"
            "```json\n"
            "{\n"
            "  \"title\": \"Paper Title\",\n"
            "  \"data_collection_methods\": [\"method1\", \"method2\"],\n"
            "  \"data_analysis_methods\": [\"analysis1\", \"analysis2\"],\n"
            "  \"domain\": \"comma-separated list of relevant domains\",\n"
            "  \"authors\": [\"Author1\", \"Author2\"]\n"
            "}\n"
            "```\n"
            "Return ONLY the JSON block. No additional commentary or explanation."
        )
    }


    user_message = {
        "role": "user",
        "content": f"Paper text:\n{text}"
    }

    try:
        response = openai.ChatCompletion.create(
            model="deepseek/deepseek-chat-v3", #-0324:free
            messages=[system_message, user_message],
            temperature=0.0,
            max_tokens=400,
            request_timeout=20,
            headers={
                "HTTP-Referer": os.getenv("OPENROUTER_REFERER", "http://localhost:3000"),
                "X-Title": os.getenv("OPENROUTER_TITLE", "ResearchAnalyzer"),
            }
        )
        return parse_llm_response(response.choices[0].message["content"])
    except OpenAIError as e:
        print("API Error:", e)
        return default_response()
    except Exception as e:
        print("Unexpected Error:", e)
        return default_response()

def parse_llm_response(raw_text: str) -> dict:
    """Robust JSON parsing with multiple fallback strategies"""
    try:
        # Debug logs
        print("===== RAW LLM RESPONSE =====")
        print(raw_text[:500])  # Print first 500 chars to avoid overwhelming the log
        
        # Clean response text
        json_str = raw_text.strip()
        
        # Extract JSON from code block if present
        if '```json' in json_str:
            json_str = json_str.split('```json')[1].split('```')[0].strip()
            print("Extracted JSON from code block")
        elif '```' in json_str:  # Handle case where it's just ``` without json
            json_str = json_str.split('```')[1].split('```')[0].strip()
            print("Extracted from generic code block")
        
        # Debug after extraction
        print("===== EXTRACTED JSON STRING =====")
        print(json_str[:500])
        
        # Find first/last braces as fallback
        json_str = json_str[json_str.find('{'):json_str.rfind('}')+1]
        
        data = json.loads(json_str)
        
        # Debug parsed data
        print("===== PARSED DATA =====")
        print(f"Title: {data.get('title', 'NOT FOUND IN RESPONSE')}")
        print(f"Keys in response: {list(data.keys())}")
        
        # Validate response structure
        # Split the domain string into a list if it contains commas
        domain_str = data.get("domain", "Not specified")
        domains = [d.strip() for d in domain_str.split(",")] if "," in domain_str else [domain_str]
        
        # Get authors, checking both plural and singular forms
        authors = data.get("authors", [])
        if not authors:  # If authors is empty, check for singular "author" field
            authors = data.get("author", [])
        
        result = {
            "data_collection_methods": data.get("data_collection_methods", []),
            "data_analysis_methods": data.get("data_analysis_methods", []),
            "domain": domains,  # Now returns a list of domains
            "authors": authors,
            "title": data.get("title", "Untitled Paper")
        }
        
        print(f"Final title being returned: {result['title']}")
        return result
    except Exception as e:
        print("Parsing Error:", e)
        print("Raw Response:", raw_text)
        return default_response()

def default_response() -> dict:
    """Return safe default values for frontend"""
    return {
        "data_collection_methods": [],
        "data_analysis_methods": [],
        "domain": "Not specified",
        "authors": [],
        "title": "Untitled Paper"
    }