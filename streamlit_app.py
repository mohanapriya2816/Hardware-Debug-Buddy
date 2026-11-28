
import streamlit as st
from groq import Groq
from PIL import Image
from io import BytesIO
import base64

# ---------------- PAGE SETTINGS ----------------

st.set_page_config(
    page_title="Hardware Debug Buddy",
    page_icon="🔧",
    layout="centered"
)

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

serial_log = st.text_area(
    "Paste your serial monitor output or error message",
    placeholder="Example: I2C device not found..."
)

extra_details = st.text_input(
    "Optional: Describe your circuit",
    placeholder="Example: Arduino Uno with LED and resistor"
)

# ---------------- AI ANALYSIS ----------------

if st.button("🔍 Analyze Circuit", type="primary"):

    if uploaded_image is None and not serial_log.strip():
        st.warning("Please upload an image or enter an error message.")
        st.stop()

    try:
        client = Groq(
            api_key=st.secrets["GROQ_API_KEY"]
        )

        prompt = f"""
You are Hardware Debug Buddy, an educational electronics
troubleshooting assistant.

Analyze the supplied circuit image and/or error log.

Additional circuit details:
{extra_details if extra_details else "Not provided"}

Serial monitor or error log:
{serial_log if serial_log else "Not provided"}

Please structure your answer with these sections:

1. What you can observe
2. Possible faults ranked from most to least plausible
3. Why each fault may cause the problem
4. What the user should check first
5. Step-by-step verification instructions
6. Possible fixes
7. Safety precautions

Important rules:
- Do not claim a fault is confirmed from an image alone.
- Clearly distinguish visible observations from assumptions.
- Do not invent component values or connections that cannot be read.
- Ask for a clearer image or measurements when necessary.
- Mention that power should be disconnected before changing wiring.
- Warn users not to work on mains-voltage circuits.
- Treat confidence as a qualitative estimate, not a measured probability.
"""

        content = [{"type": "text", "text": prompt}]

        if uploaded_image is not None:
            image = Image.open(uploaded_image).convert("RGB")

            # Resize large images to reduce request size
            image.thumbnail((1200, 1200))

            buffer = BytesIO()
            image.save(buffer, format="JPEG", quality=85)

            encoded_image = base64.b64encode(
                buffer.getvalue()
            ).decode("utf-8")

            content.append({
                "type": "image_url",
                "image_url": {
                    "url": f"data:image/jpeg;base64,{encoded_image}"
                }
            })

        with st.spinner("AI is analyzing your circuit..."):

            response = client.chat.completions.create(
                model="qwen/qwen3.8-27b",
                messages=[
                    {
                        "role": "user",
                        "content": content
                    }
                ],
                temperature=0.2,
                max_completion_tokens=1500
            )

        answer = response.choices[0].message.content

        st.subheader("🧠 Analysis Results")
        st.markdown(answer)

    except KeyError:
        st.error(
            "Groq API key not found. Check your "
            ".streamlit/secrets.toml file."
        )

    except Exception as e:
        st.error(f"Something went wrong: {e}")

# ---------------- FOOTER ----------------

st.divider()
st.caption(
    "Hardware Debug Buddy | Educational prototype | "
    "Always verify electrical faults with proper measurements."
)