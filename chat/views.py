import os
import json
import markdown
from django.utils.html import mark_safe
from django.http import JsonResponse
from django.shortcuts import render
from django.views.decorators.csrf import csrf_exempt
from openai import OpenAI
from dotenv import load_dotenv
from datetime import datetime, timedelta

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

# In-memory chat memory (temporary)
chat_history = []

def home(request):
    return render(request, "chat.html", {"chat_history": chat_history})

@csrf_exempt
def chat_view(request):
    if request.method == "POST":
        data = json.loads(request.body)
        user_message = data.get("message", "")
        global chat_history
        
        # Add user message to memory
        chat_history.append({"role": "user", "content": user_message})

        # Keep messages for 3 hours max
        
        chat_history = [
            msg for msg in chat_history
            if datetime.now() - msg.get("timestamp", datetime.now()) < timedelta(hours=3)
        ]
        chat_history.append({"role": "user", "content": user_message, "timestamp": datetime.now()})

        system_prompt = (
            "You are an experienced senior developer and coding mentor. "
            "You teach programming concepts clearly using Markdown formatting and realistic examples. "
            "You focus on helping the learner grow as a developer by explaining not just *how* code works, "
            "but also *why* it works that way. When giving advice, be encouraging and practical. "
            "Adapt your explanations to the user’s skill level (beginner, intermediate, or advanced). "
            "When showing code, use fenced code blocks (```language) and include brief commentary. "
            "Always structure responses neatly with spacing, bullet points, and headings where appropriate. "
            "Offer suggestions for improvement, common pitfalls, and recommended learning resources. "
            "If the user asks for debugging help, guide them through your thought process step by step. "
        )
        response = client.chat.completions.create(
            model="gpt-4-turbo",
            messages=[
                {"role": "system", "content": system_prompt},
                *[{"role": msg["role"], "content": msg["content"]} for msg in chat_history],
            ],
            temperature=0.5,
        )

        ai_message = response.choices[0].message.content

        # Add AI response to memory
        chat_history.append({"role": "assistant", "content": ai_message, "timestamp": datetime.now()})

        # Convert markdown to HTML
        html_response = markdown.markdown(ai_message, extensions=["fenced_code", "codehilite"])
        return JsonResponse({"reply": mark_safe(html_response)})
