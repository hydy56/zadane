from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
import os
import requests
import logging

router = APIRouter(prefix="/api/ai", tags=["AI"])

# Odczytaj z environment Dockera
OLLAMA_URL = os.getenv("OLLAMA_URL", "http://ollama:11434")

print(f"🔧 AI Module - OLLAMA_URL: {OLLAMA_URL}")

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class PromptRequest(BaseModel):
    prompt: str

@router.post("/ask")
async def ask_ai(request: PromptRequest):
    prompt = request.prompt
    try:
        logger.info(f"=== AI Request Started ===")
        logger.info(f"OLLAMA_URL: {OLLAMA_URL}")
        logger.info(f"Prompt: {prompt}")

        # Test connection
        test_response = requests.get(f"{OLLAMA_URL}/api/tags", timeout=10)
        logger.info(f"Connection test: {test_response.status_code}")

        if test_response.status_code != 200:
            raise HTTPException(status_code=500, detail="Cannot connect to Ollama")

        # Generate response
        payload = {
            "model": "llama3",
            "prompt": prompt,
            "stream": False
        }

        logger.info(f"Sending request to Ollama...")
        response = requests.post(
            f"{OLLAMA_URL}/api/generate",
            json=payload,
            timeout=120
        )

        logger.info(f"Ollama response status: {response.status_code}")

        if response.status_code == 200:
            data = response.json()
            response_text = data.get("response", "")
            logger.info(f"Success! Response: {response_text[:100]}...")
            return {"response": response_text}
        else:
            logger.error(f"Ollama error: {response.text}")
            raise HTTPException(status_code=500, detail="Ollama processing error")

    except requests.exceptions.Timeout:
        logger.error("Request timeout")
        raise HTTPException(status_code=500, detail="Request timeout")
    except requests.exceptions.ConnectionError:
        logger.error("Connection error")
        raise HTTPException(status_code=500, detail="Cannot connect to Ollama")
    except Exception as e:
        logger.error(f"Unexpected error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))