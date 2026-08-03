import os
from pathlib import Path
from groq import Groq
from dotenv import load_dotenv
from pydantic import BaseModel, EmailStr
from typing import List, Optional
import time
import json
from pypdf import PdfReader
from fastapi import FastAPI
from fastapi.responses import StreamingResponse


app = FastAPI()

load_dotenv()
my_api_key = os.getenv("GROQ_API_KEY")
if not my_api_key:
  raise ValueError("Not found API")

client = Groq(api_key=my_api_key)

model = "llama-3.3-70b-versatile"
# model = "openai/gpt-oss-120b"

from typing import List, Optional
from pydantic import BaseModel, EmailStr


# -------------------------
# Education
# -------------------------
class Education(BaseModel):
    college: str
    degree: str
    start_year: int
    end_year: int
    cgpa: float


# -------------------------
# Project
# -------------------------
class Project(BaseModel):
    name: str
    description: str
    technologies: List[str]
    features: List[str]
    github: Optional[str] = None
    live_demo: Optional[str] = None


# -------------------------
# Candidate
# -------------------------
class Candidate(BaseModel):
    # Personal Information
    name: str
    phone: str
    email: EmailStr
    github: str
    linkedin: str

    # Professional Summary
    summary: str

    # Education
    education: Education

    # Technical Skills
    programming_languages: List[str]
    frontend: List[str]
    backend: List[str]
    database: List[str]
    ai_ml: List[str]
    tools: List[str]

    # Projects
    projects: List[Project]

    # Currently Learning
    currently_learning: List[str]

    # Languages
    languages: List[str]

schema = Candidate.model_json_schema()


   

# Read Candidate resume pdf

def parsedResume(file_path):
  # open file
  system_prompt = f"""
You are an expert resume parser.

Extract structured candidate information from the resume.

Return ONLY valid JSON.

The JSON MUST strictly follow this schema:

{schema}

Rules:
- Do not add extra fields.
- Do not remove required fields.
- If information is missing, use null or an empty list.
- Return raw text values only.
- Return email addresses, phone numbers, and URLs as plain text.
- Do not infer or invent information that is not explicitly present in the resume.
- Do not include explanations.
- Do not use markdown.
- Do not wrap the response inside code fences.

The first character of your response must be {{
The last character of your response must be }}
If a list field has no value, return an empty list [].
Never return null for list fields.
Never return null for linkedin.
If unavailable, return an empty string "".
"""
  
  reader = PdfReader(file_path)
  # empty string
  text = ""

  for page in reader.pages:
    # extract page text
    page_text = page.extract_text()
    if page_text:
      text += page_text + "\n"
    user_prompt = f""" parse this resume {text}"""
    messages = [
    {
        "role": "system",
        "content": system_prompt
    },
    {
        "role": "user",
        "content": user_prompt
    }]
   
    ans = CallToLLM(messages)
    # print(ans)
    candidate = validJson(ans)




  return candidate



# text = read_pdf()
# # print(text)  

# LLM Call


def CallToLLMStream(messages):

  response = client.chat.completions.create(model=model,messages=messages,temperature=0.7,stream=True)
  
  answer = ''
  for chunk in response:
     delta = chunk.choices[0].delta.content
    #  print(delta)
     if delta:
         answer += delta
     yield str(delta)
             
     messages.append({
        "role": "assistant",
        "content": answer
    })
  
 
   
#   return response.choices[0].message.content

def CallToLLM(messages):
    response = client.chat.completions.create(
        model=model,
        messages=messages,
        temperature=0.7,
        stream=False,   
    )
    return response.choices[0].message.content




def validJson(ans):
    try:
        # Remove markdown if LLM returns it
        ans = ans.replace("```json", "")
        ans = ans.replace("```", "")
        ans = ans.strip()

        # Convert JSON string to Candidate object
        candidate = Candidate.model_validate(
            json.loads(ans)
        )

    except Exception as e:
        print("Invalid JSON:", e)
        return None

    # Save validated JSON
    with open("candidate.json", "w", encoding="utf-8") as f:
        json.dump(
            candidate.model_dump(),
            f,
            indent=4,
            ensure_ascii=False
        )

    return candidate

  

result = parsedResume("resume/resume.pdf")
# print(result)

# load candidate.json 

def loadCandidate():
   with open("candidate.json","r", encoding="utf-8") as f:
      return json.load(f)

loadedCandidate =  loadCandidate()


system_prompt = f"""
You are the AI representative of this candidate.

Answer ONLY using the candidate information below.

Rules:

- Never hallucinate.
- Never invent skills.
- Never assume anything.
- If information is not available,
  say:
  "I don't have that information."

Candidate Information:

{json.dumps(loadedCandidate, indent=2)}
"""


@app.get("/")
def home():
    return {"message": "Server is running"}

class UserQuestion(BaseModel):
    question: str

@app.post("/chat")
async def chat(data: UserQuestion):
     messages = [
  {
  "role":"system",
  "content":system_prompt
  },
 
   
]
 
    # question = input("Ask about candidate : ")
     question = data.question
     messages.append({
        "role": "user",
        "content": question
    })

    


     return StreamingResponse(
        CallToLLMStream(messages),
        media_type="text/plain"
    )
    # print(answer)





