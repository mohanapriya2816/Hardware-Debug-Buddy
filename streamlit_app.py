
import base64
from io import BytesIO

import streamlit as st
from groq import Groq
from PIL import Image

# Vision-capable model on Groq
MODEL = "qwen/qwen3.8-27b"

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="Hardware Debug Buddy",
    page_icon="🔧",
    layout="centered"
)

if "history" not in st.session_state:
    st.session_state.history = []

if "last_result" not in st.session_state:
    st.session_state.last_result = None


# ---------------- HELPERS ----------------

def build_prompt(board, components, problem, extra_details, serial_log):
    return f"""
You are Hardware Debug Buddy, an AI-powered electronics
troubleshooting assistant.

Analyze the uploaded circuit image (if provided) and the serial monitor output.

CIRCUIT INFORMATION:
Development board: {board}
Components used: {", ".join(components) if components else "Not specified"}
Reported problem: {problem}
Additional details: {extra_details if extra_details else "None"}

SERIAL MONITOR OUTPUT:
{serial_log if serial_log else "No serial output provided"}

YOUR TASKS:

1. OBSERVATIONS
Describe what you can actually observe in the circuit image.

2. POSSIBLE FAULTS
Identify possible hardware faults and rank them
from most likely to least likely.

Consider:
- Wrong resistor value
- Missing common ground
- Floating GPIO pin
- Incorrect wiring
- Missing pull-up resistor
- Reverse LED polarity
- Power supply problems
- I2C or SPI communication errors

3. REASON FOR FAULT
Explain why each possible fault may cause the problem.

4. WHAT TO CHECK FIRST
Give the most important checks first.

5. VERIFICATION
Give step-by-step instructions to verify each possible fault.

6. SUGGESTED FIXES
Explain how the user can correct the problem.

7. SAFETY
Mention precautions before making circuit changes.

IMPORTANT RULES:
- Be concise so the whole answer fits in about 600 words.
- Do not claim a fault is confirmed without evidence.
- Separate visible observations from assumptions.
- Never invent component values or connections.
- Ask for clearer images or measurements if necessary.
- Recommend disconnecting power before changing wiring.
- Warn against working on mains-voltage circuits.
- Do not treat qualitative confidence as a calibrated probability.
- If the serial log and image suggest different problems,
  explain that clearly.
"""


def encode_image(uploaded_file):
    image = Image.open(uploaded_file).convert("RGB")

    # Resize large images to reduce request size
    image.thumbnail((1200, 1200))

    buffer = BytesIO()
    image.save(buffer, format="JPEG", quality=85)

    return base64.b64encode(buffer.getvalue()).decode("utf-8")


# ---------------- TITLE ----------------

st.title("🔧 Hardware Debug Buddy")
st.write("AI-powered assistant for identifying possible hardware circuit faults.")

st.info(
    "Upload a circuit image, paste an error log, or do both "
    "to get troubleshooting suggestions."
)

# ---------------- INPUTS ----------------

uploaded_image = st.file_uploader(
    "Upload your circuit image",
    type=["jpg", "jpeg", "png"]
)

if uploaded_image:
    st.image(uploaded_image, caption="Uploaded circuit", width="stretch")

st.subheader("🧪 Sample Error Logs")

sample = st.selectbox(
    "Choose a sample",
    [
        "Select example",
        "I2C Error",
        "Power Supply Error",
        "Sensor Error"
    ]
)

samples = {
    "I2C Error":
        "ERROR: I2C device not found at address 0x27",
    "Power Supply Error":
        "Brownout detector was triggered. Voltage unstable.",
    "Sensor Error":
        "ERROR: Temperature sensor not detected."
}

serial_default = samples.get(sample, "")

serial_log = st.text_area(
    "Paste your serial monitor output or error message",
    value=serial_default,
    placeholder="Example: I2C device not found..."
)

st.subheader("Circuit Information")

board = st.selectbox(
    "Select your development board",
    ["Arduino Uno", "Arduino Nano", "ESP32",
     "Raspberry Pi", "Other"]
)

components = st.multiselect(
    "Select components used",
    ["LED", "Resistor", "Capacitor",
     "Push Button", "Temperature Sensor",
     "I2C LCD", "Ultrasonic Sensor",
     "Buzzer", "Relay", "Other"]
)

problem = st.selectbox(
    "What problem are you experiencing?",
    [
        "Circuit not working",
        "LED not glowing",
        "Sensor not detected",
        "I2C communication error",
        "Power supply issue",
        "Unexpected output",
        "Other"
    ]
)

extra_details = st.text_input(
    "Additional circuit details",
    placeholder="Describe your circuit..."
)

# ---------------- AI ANALYSIS ----------------

if st.button("🔍 Analyze Circuit", type="primary"):

    if uploaded_image is None and not serial_log.strip():
        st.warning("Please upload an image or enter an error message.")
        st.stop()

    try:
        client = Groq(api_key=st.secrets["GROQ_API_KEY"])

        prompt = build_prompt(
            board, components, problem, extra_details, serial_log
        )

        content = [{"type": "text", "text": prompt}]

        if uploaded_image is not None:
            encoded_image = encode_image(uploaded_image)
            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{encoded_image}"
                }
            })

        with st.spinner("AI is analyzing your circuit..."):
            response = client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": content}],
                temperature=0.2,
                max_completion_tokens=900
            )

        answer = response.choices[0].message.content

        st.session_state.last_result = answer
        st.session_state.history.append({
            "problem": problem,
            "board": board,
            "result": answer
        })

    except KeyError:
        st.error(
            "Groq API key not found. Check your "
            ".streamlit/secrets.toml file (or the Secrets box on "
            "Streamlit Cloud)."
        )

    except Exception as e:
        if "429" in str(e) or "rate_limit" in str(e):
            st.error(
                "Groq's free-tier limit was reached. "
                "Please wait about a minute and try again."
            )
        else:
            st.error(f"Something went wrong: {e}")

# ---------------- RESULTS ----------------

if st.session_state.last_result:
    st.subheader("🧠 Analysis Results")
    st.markdown(st.session_state.last_result)

    st.download_button(
        label="📥 Download Fault Report",
        data=st.session_state.last_result,
        file_name="hardware_fault_report.txt",
        mime="text/plain"
    )

# ---------------- CHECKLIST ----------------

st.subheader("🔧 Troubleshooting Checklist")

checks = [
    "Check power supply connections",
    "Check common ground connection",
    "Inspect jumper wires",
    "Verify resistor values",
    "Check component polarity",
    "Verify sensor connections"
]

for check in checks:
    st.checkbox(check)

# ---------------- HISTORY ----------------

st.divider()
st.subheader("📚 Previous Analysis")

for item in reversed(st.session_state.history):
    with st.expander(f"{item['board']} - {item['problem']}"):
        st.write(item["result"])

if st.button("Clear History"):
    st.session_state.history = []
    st.session_state.last_result = None
    st.rerun()

# ---------------- FOOTER ----------------

st.divider()
st.caption(
    "Hardware Debug Buddy | Educational prototype | "
    "Always verify electrical faults with proper measurements."
)