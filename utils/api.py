import os
from typing import Optional, Dict, Any
from openai import OpenAI
import requests
import logging


logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger(__name__)

logging.getLogger('httpx').setLevel(logging.WARNING)
logging.getLogger('openai').setLevel(logging.WARNING)

# Read API keys from environment variables
API_KEY = os.environ.get("OPENROUTER_API_KEY", "")
READ_API_KEY = os.environ.get("JINA_API_KEY", "")
FACT_Model = "google/gemini-2.5-flash-lite"
Model = "google/gemini-2.5-pro"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
REASONING_MAX_TOKENS = 16000
MAX_OUTPUT_TOKENS = 60000
REQUEST_TIMEOUT_S = 600


class AIClient:

    def __init__(self, api_key: Optional[str] = None, model: str = Model):
        self.api_key = api_key or os.environ.get("OPENROUTER_API_KEY") or API_KEY
        if not self.api_key:
            raise ValueError(
                "OpenRouter API key not provided! Please set OPENROUTER_API_KEY environment variable."
            )

        self.client = OpenAI(
            base_url=OPENROUTER_BASE_URL,
            api_key=self.api_key,
            timeout=REQUEST_TIMEOUT_S,
        )
        self.model = model

    def generate(self, user_prompt: str, system_prompt: str = "", model: Optional[str] = None) -> str:
        model_to_use = model or self.model

        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_prompt})

        try:
            response = self.client.chat.completions.create(
                model=model_to_use,
                messages=messages,
                max_tokens=MAX_OUTPUT_TOKENS,
                extra_body={"reasoning": {"max_tokens": REASONING_MAX_TOKENS}},
            )
            return response.choices[0].message.content or ""
        except Exception as e:
            raise Exception(f"Failed to generate content: {str(e)}")

class WebScrapingJinaTool:
    def __init__(self, api_key: str = None):
        self.api_key = api_key or os.environ.get("JINA_API_KEY")
        if not self.api_key:
            raise ValueError("Jina API key not provided! Please set JINA_API_KEY environment variable.")

    def __call__(self, url: str) -> Dict[str, Any]:
        try:
            jina_url = f'https://r.jina.ai/{url}'
            headers = {
                "Accept": "application/json",
                'Authorization': self.api_key,
                'X-Timeout': "60000",
                "X-With-Generated-Alt": "true",
            }
            response = requests.get(jina_url, headers=headers)

            if response.status_code != 200:
                raise Exception(f"Jina AI Reader Failed for {url}: {response.status_code}")

            response_dict = response.json()

            return {
                'url': response_dict['data']['url'],
                'title': response_dict['data']['title'],
                'description': response_dict['data']['description'],
                'content': response_dict['data']['content'],
                'publish_time': response_dict['data'].get('publishedTime', 'unknown')
            }

        except Exception as e:
            logger.error(str(e))
            return {
                'url': url,
                'content': '',
                'error': str(e)
            }
        
jina_tool = WebScrapingJinaTool()

def scrape_url(url: str) -> Dict[str, Any]:
    return jina_tool(url)
    
def call_model(user_prompt: str) -> str:
    client = AIClient(model=FACT_Model)
    return client.generate(user_prompt)

if __name__ == "__main__":
    url = ""
    result = scrape_url(url)
    print(result)