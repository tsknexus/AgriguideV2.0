import streamlit as st
import os
from dotenv import load_dotenv
from google import genai
from google.genai import types
from gtts import gTTS
import base64
from PIL import Image
import io
from streamlit_mic_recorder import speech_to_text

# 1. Setup
load_dotenv()
API_KEY = os.getenv("GEMINI_API_KEY")
MODEL_ID = "gemini-2.5-flash" # Current 2026 Stable Model

if not API_KEY:
    st.error("❌ API Key not found in .env file!")
    st.stop()

# Initialize the new SDK client
client = genai.Client(api_key=API_KEY)

# 2. System Prompt
SYSTEM_PROMPT = """
You are AgriGuide, an expert AI Agricultural Consultant for farmers.
- Identify crop diseases from images.
- Provide Organic and Chemical cures.
- Use bold headings and bullet points.
"""

# 3. Audio Helper
def play_audio(text):
    """Converts summary text to speech."""
    try:
        tts = gTTS(text=text, lang='en')
        fp = io.BytesIO()
        tts.write_to_fp(fp)
        fp.seek(0)
        b64 = base64.b64encode(fp.read()).decode()
        st.markdown(f'<audio autoplay="true" src="data:audio/mp3;base64,{b64}">', unsafe_allow_html=True)
    except:
        pass

# 4. UI
st.set_page_config(page_title="AgriGuide AI", page_icon="🌱")
st.title("🌱 AgriGuide: AI Farmer Assistant")

with st.sidebar:
    st.header("Scan Crop")
    uploaded_file = st.file_uploader("Upload leaf image", type=["jpg", "jpeg", "png"])
    if uploaded_file:
        img = Image.open(uploaded_file)
        st.image(img, use_container_width=True)

# Input Section
st.subheader("Ask a Question")
col1, col2 = st.columns([0.8, 0.2])
with col1:
    user_text = st.chat_input("Ask about pests or fertilizers...")
with col2:
    voice_input = speech_to_text(start_prompt="🎤", stop_prompt="⏹️", key="speech")

# 5. Analysis Logic
final_input = user_text or voice_input

if final_input or uploaded_file:
    contents = []
    if final_input: contents.append(final_input)
    if uploaded_file: contents.append(img)

    st.markdown("---")
    st.subheader("📋 AgriGuide Diagnosis")
    
    # Use streaming for instant feedback
    try:
        response_container = st.empty()
        full_text = ""
        
        # STREAMING CALL: No more waiting for the whole response!
        for chunk in client.models.generate_content_stream(
            model=MODEL_ID,
            contents=contents,
            config=types.GenerateContentConfig(system_instruction=SYSTEM_PROMPT)
        ):
            full_text += chunk.text
            response_container.markdown(full_text)
        
        # Voice Summary (Non-blocking)
        summary_response = client.models.generate_content(
            model=MODEL_ID,
            contents=f"Summarize this in 1 short sentence for audio: {full_text}"
        )
        st.info(f"🔊 Audio Summary: {summary_response.text}")
        play_audio(summary_response.text)

    except Exception as e:
        if "429" in str(e):
            st.error("⚠️ Server busy. Please wait 20 seconds.")
        else:
            st.error(f"Error: {e}")

st.markdown("---")
st.caption("TSKNEXUS | Francis Xavier Engineering College | 2026")
