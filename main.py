from fastapi import FastAPI, Request, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
import time
import os
import threading
import tempfile
import sounddevice as sd
import scipy.io.wavfile as wav
import speech_recognition as sr
import pyttsx3
import datetime
import webbrowser

# Initialize Text-to-Speech Engine
engine = pyttsx3.init()
engine.setProperty('rate', 150)

def speak_text(text):
    def run_speech():
        # Initialize a new engine inside the thread for thread-safety on Windows
        local_engine = pyttsx3.init()
        local_engine.setProperty('rate', 150)
        local_engine.say(text)
        local_engine.runAndWait()
    threading.Thread(target=run_speech).start()

def record_and_transcribe():
    fs = 44100  # Sample rate
    seconds = 5  # Duration of recording
    
    print("Recording for 5 seconds...")
    myrecording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
    sd.wait()  # Wait until recording is finished
    print("Finished recording.")
    
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_wav:
        temp_wav_name = temp_wav.name
        
    wav.write(temp_wav_name, fs, myrecording)
    
    recognizer = sr.Recognizer()
    try:
        with sr.AudioFile(temp_wav_name) as source:
            audio_data = recognizer.record(source)
            text = recognizer.recognize_google(audio_data)
            return text
    except sr.UnknownValueError:
        return "Sorry, I could not understand the audio."
    except sr.RequestError:
        return "Sorry, could not request results from the speech recognition service."
    finally:
        if os.path.exists(temp_wav_name):
            os.remove(temp_wav_name)

app = FastAPI(title="Plant Green Inertia AI Assistant")

templates = Jinja2Templates(directory=".")

chat_history = [
    {
        "role": "assistant",
        "content": "Hello! 👋 Welcome to Plant Green Inertia. I'm your Virtual AI Assistant, here to bridge the gap between college and the industry! <br><br>How can I help you kickstart your career today? Are you looking for courses, internships, or general career guidance?"
    }
]

# Enable CORS so the browser can make requests to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Define the structure of incoming chat messages
class ChatRequest(BaseModel):
    message: str

def get_assistant_response(input_text: str) -> str:
    """The 'Brain' of the AI assistant written in Python."""
    lower_input = input_text.lower()

    # Task Automation: Time and Date
    if "time" in lower_input and "what" in lower_input:
        current_time = datetime.datetime.now().strftime("%I:%M %p")
        return f"The current time is {current_time}."
        
    if "date" in lower_input and "what" in lower_input:
        current_date = datetime.datetime.now().strftime("%B %d, %Y")
        return f"Today's date is {current_date}."

    # Task Automation: Note Taking
    if lower_input.startswith("take a note") or lower_input.startswith("remind me to"):
        note_content = lower_input.replace("take a note", "").replace("remind me to", "").strip()
        if note_content.startswith("to "):
            note_content = note_content[3:]
        
        with open("notes.txt", "a") as f:
            f.write(f"- {note_content}\n")
        return f"Got it. I've saved a note: {note_content}."

    # Task Automation: Read Notes
    if "read my notes" in lower_input or "what are my notes" in lower_input:
        try:
            with open("notes.txt", "r") as f:
                notes = f.readlines()
            if not notes:
                return "Your notes are currently empty."
            notes_str = "<br>".join(notes)
            return f"Here are your notes:<br>{notes_str}"
        except FileNotFoundError:
            return "You don't have any saved notes yet."

    # Task Automation: Open Website
    if lower_input.startswith("open "):
        website = lower_input.replace("open ", "").strip()
        url = ""
        if "google" in website:
            url = "https://www.google.com"
        elif "youtube" in website:
            url = "https://www.youtube.com"
        elif "github" in website:
            url = "https://www.github.com"
        elif "plant green inertia" in website or "plant green" in website:
            url = "https://plantgreeninertia.com"
        else:
            website_formatted = website.replace(" ", "")
            url = f"https://www.{website_formatted}.com"
        
        webbrowser.open(url)
        return f"Opening {website} for you."

    if any(word in lower_input for word in ['course', 'learn', 'training']):
        return "Great! What field are you interested in? We offer courses in Digital Marketing, Full Stack Development, Data Science, Soft Skills, and Entrepreneurship. Let me know your interest, and I'll give you details on duration and benefits!"
    
    if any(word in lower_input for word in ['intern', 'experience', 'project']):
        return "Yes! We offer hands-on internship programs where you can work on real-time projects and gain practical experience. Are you looking for an internship in a specific technical field or marketing?"

    if any(word in lower_input for word in ['career', 'confused', 'help', 'job', 'guidance']):
        return "No problem! I can help you evaluate your options. Tell me your core interests and strengths, and I will suggest a suitable path or training program to improve your employability."

    if any(word in lower_input for word in ['it', 'tech', 'full stack', 'data science', 'development']):
        return "Excellent choice! Our tech programs like Full Stack Development and Data Science focus on bridging the gap between college concepts and industry requirements. You'll get hands-on project experience. Shall I get you the syllabus for one of these?"

    if any(word in lower_input for word in ['marketing', 'digital marketing', 'soft skills', 'entrepreneurship']):
        return "That's a fantastic field! Our Digital Marketing and Soft Skills programs are designed to make you stand out and improve your career readiness. Would you like to know more about the outcomes of these programs?"

    # Catch-all Motivational response
    return "That sounds interesting! My goal is to help you improve your employability and career readiness. How else can I assist you with your learning or career goals today?"

@app.post("/submit")
async def submit_text(request: Request, user_text: str = Form(...)):
    if user_text.strip():
        chat_history.append({"role": "user", "content": user_text})
        reply = get_assistant_response(user_text)
        chat_history.append({"role": "assistant", "content": reply})
    return templates.TemplateResponse(request=request, name="index.html", context={"chat_history": chat_history})

@app.post("/voice")
async def submit_voice(request: Request):
    user_text = record_and_transcribe()
    if user_text.startswith("Sorry"):
        chat_history.append({"role": "assistant", "content": user_text})
        speak_text(user_text)
    else:
        chat_history.append({"role": "user", "content": user_text})
        reply = get_assistant_response(user_text)
        chat_history.append({"role": "assistant", "content": reply})
        speak_text(reply)
    
    return templates.TemplateResponse(request=request, name="index.html", context={"chat_history": chat_history})

@app.get("/")
async def get_index(request: Request):
    return templates.TemplateResponse(request=request, name="index.html", context={"chat_history": chat_history})

# Mount the current directory for static files (like style.css)
app.mount("/", StaticFiles(directory=".", html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=False)
