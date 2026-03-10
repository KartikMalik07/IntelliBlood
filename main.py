import streamlit as st

st.set_page_config(
    page_title="Blood Test Analyzer",
    page_icon="🩺",
    layout="wide"
)

from openai import OpenAI
import base64
from PIL import Image
import PyPDF2
import tempfile
import os
from dotenv import load_dotenv
import time
import warnings

warnings.filterwarnings('ignore', category=FutureWarning)

load_dotenv()

api_key = os.getenv("OPENROUTER_API_KEY") or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
if not api_key:
    st.error("❌ OpenRouter API key not found!")
    st.info("Please create a .env file with: OPENROUTER_API_KEY=your_key_here")
    st.info("Get your API key from: https://openrouter.ai/keys")
    st.stop()

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=api_key,
)

MAX_RETRIES = 3
RETRY_DELAY = 2


def analyze_medical_report(content, content_type):
    prompt = """You are a medical AI assistant. Analyze this blood test report and provide:

1. **Key Parameters Analyzed**: List all blood parameters found
2. **Abnormal Values**: Highlight any values outside normal range
3. **Health Status**: Brief interpretation of what these values might indicate
4. **Recommendations**: General health advice (NOT medical diagnosis)
5. **Important Note**: Remind user to consult healthcare professional

Format the response clearly with sections and bullet points.
Remember: This is educational only, not a medical diagnosis."""

    for attempt in range(MAX_RETRIES):
        try:
            if content_type == "image":
                from io import BytesIO
                buffer = BytesIO()
                content.save(buffer, format='PNG')
                image_bytes = buffer.getvalue()
                base64_string = base64.b64encode(image_bytes).decode('utf-8')
                messages = [
                    {"role": "user", "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{base64_string}"}}
                    ]}
                ]
                response = client.chat.completions.create(model="openai/gpt-4o-mini", messages=messages)
            else:
                # automatically split large text into manageable chunks
                max_chars = 30000
                if len(content) <= max_chars:
                    messages = [{"role": "user", "content": f"{prompt}\n\n{content}"}]
                    response = client.chat.completions.create(model="openai/gpt-4o-mini", messages=messages)
                else:
                    # break the document into chunks and process sequentially
                    parts = [content[i : i + max_chars] for i in range(0, len(content), max_chars)]
                    st.warning(
                        f"⚠️ Report is large ({len(content)} characters); splitting into {len(parts)} parts for processing"
                    )
                    combined_responses = []
                    for idx, part in enumerate(parts, start=1):
                        try:
                            messages = [{"role": "user", "content": f"{prompt}\n\n{part}"}]
                            resp = client.chat.completions.create(model="openai/gpt-4o-mini", messages=messages)
                            if resp and resp.choices:
                                combined_responses.append(f"--- Part {idx} ---\n" + resp.choices[0].message.content)
                            else:
                                combined_responses.append(f"--- Part {idx} ---\n<no response>\n")
                        except Exception as chunk_err:
                            combined_responses.append(f"--- Part {idx} ---\n<error: {str(chunk_err)}>\n")
                    return "\n".join(combined_responses)

            if response and response.choices:
                return response.choices[0].message.content
            else:
                raise ValueError("Empty response from API")

        except Exception as e:
            if attempt < MAX_RETRIES - 1:
                st.warning(f"⚠️ Retrying in {RETRY_DELAY}s... (Attempt {attempt + 1}/{MAX_RETRIES})")
                time.sleep(RETRY_DELAY)
            else:
                st.error(f"❌ Failed after {MAX_RETRIES} attempts: {str(e)}")
                return fallback_analysis(content, content_type)


def fallback_analysis(content, content_type):
    st.warning("⚠️ Using fallback analysis due to API issues")
    if content_type == "image":
        return """### ⚠️ Fallback Analysis (Image)
**Status**: Unable to analyze image due to API issues
**Recommendations**:
1. Try again in a few minutes
2. Check your API key and quota
3. Consult a healthcare professional for accurate interpretation"""
    else:
        word_count = len(content.split())
        lines = content.split('\n')
        return f"""### ⚠️ Fallback Analysis (Text)
**Document Statistics**:
- Word Count: ~{word_count} words
- Lines: {len(lines)}

**Content Preview**:
```
{content[:500]}...
```
**Recommendations**:
1. Document uploaded successfully but AI analysis unavailable
2. Try again in a few minutes
3. Consult with a healthcare professional for accurate interpretation"""


def extract_text_from_pdf(pdf_file):
    try:
        pdf_reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for page_num, page in enumerate(pdf_reader.pages, 1):
            page_text = page.extract_text()
            if page_text:
                text += f"\n--- Page {page_num} ---\n{page_text}"
        if not text.strip():
            st.warning("⚠️ No text could be extracted from PDF. It might be image-based.")
            return None
        return text
    except Exception as e:
        st.error(f"❌ Error extracting PDF text: {str(e)}")
        return None


def main():
    st.title("🩺 AI-Powered Blood Test Report Analyzer")
    st.markdown("""
    Upload your blood test report (PDF or Image) for AI-powered analysis.

    ⚠️ **Disclaimer**: This tool provides educational insights only and is NOT a substitute for professional medical advice.
    """)

    with st.sidebar:
        st.header("ℹ️ About")
        st.info("""
        This tool uses OpenRouter AI to:
        - Extract blood test parameters
        - Identify abnormal values
        - Provide health insights
        - Suggest general recommendations

        **Always consult a healthcare professional for medical decisions.**
        """)
        st.header("📋 Supported Formats")
        st.write("- **Images**: JPG, JPEG, PNG")
        st.write("- **PDFs**: Text-based PDFs")
        st.header("🔑 API Status")
        if api_key:
            st.success("✅ API Key Loaded")
        else:
            st.error("❌ No API Key")

    file_type = st.radio("Select file type:", ("Image", "PDF"), horizontal=True)

    if file_type == "Image":
        uploaded_file = st.file_uploader("Choose a blood test report image", type=["jpg", "jpeg", "png"])
        if uploaded_file is not None:
            col1, col2 = st.columns([1, 1])
            with col1:
                st.subheader("📄 Uploaded Report")
                try:
                    with tempfile.NamedTemporaryFile(delete=False, suffix='.png') as tmp_file:
                        tmp_file.write(uploaded_file.getvalue())
                        tmp_file_path = tmp_file.name
                    image = Image.open(tmp_file_path)
                    st.image(image, caption="Your Blood Test Report", use_column_width=True)
                except Exception as e:
                    st.error(f"❌ Error loading image: {str(e)}")
                    return
            with col2:
                st.subheader("🔍 Analysis")
                if st.button("Analyze Report", type="primary", use_container_width=True):
                    with st.spinner("🔄 Analyzing your blood test report..."):
                        try:
                            analysis = analyze_medical_report(image, "image")
                            st.markdown(analysis)
                        except Exception as e:
                            st.error(f"❌ Analysis failed: {str(e)}")
                        finally:
                            if os.path.exists(tmp_file_path):
                                os.unlink(tmp_file_path)

    else:
        uploaded_file = st.file_uploader("Choose a blood test report PDF", type=["pdf"])
        if uploaded_file is not None:
            st.success("✅ PDF uploaded successfully")
            if st.button("Analyze PDF Report", type="primary", use_container_width=True):
                with st.spinner("🔄 Extracting and analyzing your blood test report..."):
                    try:
                        with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as tmp_file:
                            tmp_file.write(uploaded_file.getvalue())
                            tmp_file_path = tmp_file.name
                        with open(tmp_file_path, 'rb') as pdf_file:
                            pdf_text = extract_text_from_pdf(pdf_file)
                        if pdf_text:
                            with st.expander("📄 View Extracted Text Preview"):
                                st.text(pdf_text[:1000] + "..." if len(pdf_text) > 1000 else pdf_text)
                            st.subheader("🔍 Analysis Results")
                            analysis = analyze_medical_report(pdf_text, "text")
                            st.markdown(analysis)
                        else:
                            st.error("❌ Could not extract text from PDF. Try uploading as an image instead.")
                    except Exception as e:
                        st.error(f"❌ Analysis failed: {str(e)}")
                    finally:
                        if os.path.exists(tmp_file_path):
                            os.unlink(tmp_file_path)

    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; color: gray; font-size: 0.9em;'>
    ⚠️ <strong>Medical Disclaimer</strong>: This tool is for educational purposes only.
    Always consult qualified healthcare professionals for medical advice, diagnosis, or treatment.
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()
