
import os
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from openai import OpenAI

load_dotenv()

api_key = os.getenv("FITAI_API_KEY")

if not api_key:
    raise RuntimeError("Missing API key in .env")

client = OpenAI(
    base_url="https://api-fit.hcmus.edu.vn/v1",
    api_key=api_key
)

app = FastAPI(title="AI Task Manager API")


class ChatRequest(BaseModel):
    message: str


@app.get("/")
def home():
    return {"message": "FIT-AI Backend is running!"}


@app.post("/api/chat")
def chat(request: ChatRequest):
    try:
        response = client.chat.completions.create(
            model="Qwen-27B",
            messages=[
                {
                    "role": "system",
                    "content": "Bạn là AI assistant hữu ích."
                },
                {
                    "role": "user",
                    "content": request.message
                }
            ]
        )

        return {
            "reply": response.choices[0].message.content
        }

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="FIT-AI request failed. Check API configuration."
        )
