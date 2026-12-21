import os
from google import genai
from google.genai import types
from dotenv import load_dotenv

load_dotenv()


def generate_embedding(text: str, is_query: bool = False):

    client = genai.Client(
        api_key=os.getenv("GEMINI_API_KEY")
    )

    task_type = (
        "RETRIEVAL_QUERY"
        if is_query
        else "RETRIEVAL_DOCUMENT"
    )

    response = client.models.embed_content(
        model="gemini-embedding-001",
        contents=text,
        config=types.EmbedContentConfig(
            task_type=task_type
        )
    )

    return response.embeddings[0].values