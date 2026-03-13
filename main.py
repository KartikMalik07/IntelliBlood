"""
main.py — IntelliBlood: Industry-Grade AI Blood Test Analysis Platform
Multi-page Streamlit app with structured extraction, charts, history, and Q&A chat.
"""

import streamlit as st

st.set_page_config(
    page_title="IntelliBlood — AI Blood Test Analyzer",
    page_icon="🩸",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Imports ─────────────────────────────────────────────────────────────────
from openai import OpenAI
from PIL import Image
import PyPDF2
import plotly.graph_objects as go
import plotly.express as px
import base64
import tempfile
import os
import time
import warnings
from datetime import datetime
from dotenv import load_dotenv

import database as db
from extractor import extract_parameters, compute_risk_score
from pdf_export import generate_pdf_report
from agents import run_full_pipeline

warnings.filterwarnings("ignore", category=FutureWarning)
load_dotenv()

# ── API Client ───────────────────────────────────────────────────────────────
api_key = os.getenv("OPENROUTER_API_KEY")
client = OpenAI(base_url="https://openrouter.ai/api/v1", api_key=api_key) if api_key else None

# ── Database init ─────────────────────────────────────────────────────────────
db.init_db()

# ── Global CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Dark background */
.stApp {
    background: linear-gradient(135deg, #0f172a 0%, #1e293b 50%, #0f172a 100%);
    color: #e2e8f0;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1a2744 100%);
    border-right: 1px solid #1e3a5f;
}
section[data-testid="stSidebar"] * { color: #cbd5e1 !important; }

/* Cards */
.intel-card {
    background: rgba(30, 41, 59, 0.85);
    border: 1px solid rgba(99, 179, 237, 0.2);
    border-radius: 16px;
    padding: 24px;
    margin-bottom: 20px;
    backdrop-filter: blur(10px);
    box-shadow: 0 8px 32px rgba(0,0,0,0.4);
    transition: transform 0.2s ease, border-color 0.2s ease;
}
.intel-card:hover { border-color: rgba(99,179,237,0.5); transform: translateY(-2px); }

/* Metric cards */
.metric-normal    { background: rgba(34,197,94,0.1);  border:1px solid rgba(34,197,94,0.4);  border-radius:12px; padding:16px; text-align:center; }
.metric-borderline{ background: rgba(234,179,8,0.1);  border:1px solid rgba(234,179,8,0.4);  border-radius:12px; padding:16px; text-align:center; }
.metric-abnormal  { background: rgba(239,68,68,0.1);  border:1px solid rgba(239,68,68,0.4);  border-radius:12px; padding:16px; text-align:center; }
.metric-unknown   { background: rgba(100,116,139,0.1);border:1px solid rgba(100,116,139,0.4);border-radius:12px; padding:16px; text-align:center; }

/* Status badges */
.badge-normal     { background:#166534; color:#bbf7d0; padding:2px 10px; border-radius:999px; font-size:0.75rem; font-weight:600; }
.badge-borderline { background:#713f12; color:#fef08a; padding:2px 10px; border-radius:999px; font-size:0.75rem; font-weight:600; }
.badge-abnormal   { background:#7f1d1d; color:#fecaca; padding:2px 10px; border-radius:999px; font-size:0.75rem; font-weight:600; }
.badge-unknown    { background:#1e293b; color:#94a3b8; padding:2px 10px; border-radius:999px; font-size:0.75rem; font-weight:600; }

/* Step progress */
.step-done    { display:inline-block; background:#166534; color:#bbf7d0; border-radius:999px; padding:4px 14px; margin:4px; font-size:0.8rem; font-weight:600; }
.step-active  { display:inline-block; background:#1e3a8a; color:#bfdbfe; border-radius:999px; padding:4px 14px; margin:4px; font-size:0.8rem; font-weight:600; animation: pulse 1.5s infinite; }
.step-pending { display:inline-block; background:#1e293b; color:#475569; border-radius:999px; padding:4px 14px; margin:4px; font-size:0.8rem; }
@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:.6} }

/* Page title */
.page-title {
    font-size:2rem; font-weight:700;
    background: linear-gradient(90deg, #63b3ed, #7c3aed);
    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
    margin-bottom: 4px;
}
.page-subtitle { color:#94a3b8; font-size:0.95rem; margin-bottom:24px; }

/* Hide Streamlit branding */
#MainMenu, footer { visibility: hidden; }

/* Buttons */
.stButton>button {
    background: linear-gradient(135deg, #2563eb, #7c3aed);
    color: white; border: none; border-radius: 10px;
    font-weight: 600; transition: all 0.2s ease;
}
.stButton>button:hover { opacity: 0.9; transform: translateY(-1px); box-shadow:0 4px 20px rgba(99,102,241,0.5); }

/* Table */
.param-table { width:100%; border-collapse:collapse; margin-top:10px; }
.param-table th { background:#1e3a5f; color:#63b3ed; padding:10px 14px; text-align:left; font-size:0.85rem; }
.param-table td { padding:9px 14px; border-bottom:1px solid rgba(255,255,255,0.05); font-size:0.85rem; color:#e2e8f0; }
.param-table tr:hover td { background:rgba(99,179,237,0.05); }

/* Chat bubbles */
.chat-user { background:rgba(37,99,235,0.2); border:1px solid rgba(37,99,235,0.4); border-radius:12px 12px 2px 12px; padding:12px 16px; margin:8px 0; }
.chat-ai   { background:rgba(30,41,59,0.8); border:1px solid rgba(99,179,237,0.2); border-radius:12px 12px 12px 2px; padding:12px 16px; margin:8px 0; }

/* Disclaimer */
.disclaimer {
    background:rgba(234,179,8,0.1); border:1px solid rgba(234,179,8,0.3);
    border-radius:12px; padding:16px; margin:16px 0;
    color:#fef08a; font-size:0.85rem;
}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────

def status_badge(status: str) -> str:
    cls = f"badge-{status.lower()}" if status.lower() in ("normal","borderline","abnormal") else "badge-unknown"
    icon = {"normal":"✅","borderline":"⚠️","abnormal":"🔴","unknown":"❓"}.get(status.lower(),"❓")
    return f'<span class="{cls}">{icon} {status.capitalize()}</span>'


def extract_text_from_pdf(pdf_file) -> str | None:
    try:
        reader = PyPDF2.PdfReader(pdf_file)
        text = ""
        for i, page in enumerate(reader.pages, 1):
            t = page.extract_text()
            if t:
                text += f"\n--- Page {i} ---\n{t}"
        return text.strip() or None
    except Exception as e:
        st.error(f"❌ PDF extraction error: {e}")
        return None


def image_to_base64(img: Image.Image) -> str:
    from io import BytesIO
    buf = BytesIO()
    img.save(buf, format="PNG")
    return base64.b64encode(buf.getvalue()).decode()


def analyze_with_agents(report_text: str, patient_info: dict, steps_placeholder) -> dict:
    """Run the 3-agent pipeline with live step progress in the UI."""

    def on_progress(step, total, message):
        labels = ["🔬 Blood Test Analyst", "📚 Research Specialist", "💡 Health Advisor"]
        html = ""
        for i, label in enumerate(labels):
            if i + 1 < step:
                html += f'<span class="step-done">✓ {label}</span>'
            elif i + 1 == step:
                html += f'<span class="step-active">⟳ {label}</span>'
            else:
                html += f'<span class="step-pending">{label}</span>'
        steps_placeholder.markdown(html, unsafe_allow_html=True)

    result = run_full_pipeline(
        report_text=report_text,
        patient_name=patient_info.get("name", ""),
        patient_age=patient_info.get("age"),
        patient_sex=patient_info.get("sex", ""),
        symptoms=patient_info.get("symptoms", ""),
        medications=patient_info.get("medications", ""),
        progress_callback=on_progress,
    )

    # Mark all done
    labels = ["🔬 Blood Test Analyst", "📚 Research Specialist", "💡 Health Advisor"]
    html = "".join(f'<span class="step-done">✓ {l}</span>' for l in labels)
    steps_placeholder.markdown(html, unsafe_allow_html=True)

    return result


def make_gauge(score: float, level: str) -> go.Figure:
    color = "#22c55e" if score >= 70 else "#eab308" if score >= 40 else "#ef4444"
    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        domain={"x": [0, 1], "y": [0, 1]},
        title={"text": f"<b>Health Score</b><br><span style='color:{color};font-size:1rem'>{level}</span>",
               "font": {"color": "#e2e8f0", "size": 18}},
        gauge={
            "axis": {"range": [0, 100], "tickcolor": "#64748b", "tickfont": {"color": "#94a3b8"}},
            "bar":  {"color": color},
            "bgcolor": "rgba(30,41,59,0.8)",
            "bordercolor": "#1e3a5f",
            "steps": [
                {"range": [0, 40],  "color": "rgba(239,68,68,0.15)"},
                {"range": [40, 70], "color": "rgba(234,179,8,0.15)"},
                {"range": [70, 100],"color": "rgba(34,197,94,0.15)"},
            ],
            "threshold": {"line": {"color": color, "width": 4}, "thickness": 0.8, "value": score},
        },
        number={"font": {"color": color, "size": 48}, "suffix": "/100"},
    ))
    fig.update_layout(
        height=280, margin=dict(l=20, r=20, t=20, b=10),
        paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def make_parameter_chart(parameters: list) -> go.Figure:
    """Horizontal bar chart showing value vs reference range for numeric params."""
    chart_params = [p for p in parameters if p.get("value_num") is not None
                    and p.get("ref_low") is not None]
    if not chart_params:
        return None

    chart_params = chart_params[:20]  # limit to 20 for readability
    names   = [p["name"][:28] for p in chart_params]
    values  = [p["value_num"] for p in chart_params]
    ref_low = [p.get("ref_low", 0) for p in chart_params]
    ref_high= [p.get("ref_high") or p["value_num"] * 1.5 for p in chart_params]
    colors  = {
        "normal":     "#22c55e",
        "borderline": "#eab308",
        "abnormal":   "#ef4444",
        "unknown":    "#64748b",
    }
    bar_colors = [colors.get(p.get("status", "unknown"), "#64748b") for p in chart_params]

    fig = go.Figure()
    # Reference range bars (background)
    for i, (lo, hi, name) in enumerate(zip(ref_low, ref_high, names)):
        fig.add_shape(type="rect",
            xref="x", yref="y",
            x0=lo, x1=hi, y0=i - 0.3, y1=i + 0.3,
            fillcolor="rgba(99,179,237,0.1)",
            line=dict(color="rgba(99,179,237,0.3)", width=1),
        )
    # Value markers
    fig.add_trace(go.Scatter(
        x=values, y=names,
        mode="markers+text",
        marker=dict(color=bar_colors, size=12, symbol="diamond",
                    line=dict(color="#0f172a", width=1)),
        text=[f"{v}" for v in values],
        textposition="middle right",
        textfont=dict(color="#e2e8f0", size=10),
        name="Your Value",
    ))
    fig.update_layout(
        xaxis=dict(showgrid=True, gridcolor="rgba(255,255,255,0.05)",
                   title="Value", title_font_color="#94a3b8", tickfont_color="#94a3b8"),
        yaxis=dict(showgrid=False, tickfont=dict(color="#e2e8f0", size=11)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.6)",
        height=max(300, len(chart_params) * 38),
        margin=dict(l=10, r=80, t=20, b=30),
        legend=dict(font_color="#94a3b8"),
        showlegend=False,
    )
    return fig


# ─────────────────────────────────────────────────────────────────────────────
# Disclaimer modal (shown once per session)
# ─────────────────────────────────────────────────────────────────────────────

def maybe_show_disclaimer():
    if not st.session_state.get("disclaimer_accepted"):
        with st.container():
            st.markdown("""
<div class="intel-card" style="max-width:700px;margin:0 auto;text-align:center">
  <h1 style="color:#63b3ed;margin-bottom:8px">🩸 IntelliBlood</h1>
  <p style="color:#94a3b8;font-size:0.95rem">AI-Powered Blood Test Analysis Platform</p>
  <div class="disclaimer" style="text-align:left;margin:24px 0">
    <strong>⚠️ Medical Disclaimer</strong><br><br>
    This application uses Artificial Intelligence to analyze blood test reports.
    The results are intended for <strong>educational and informational purposes only</strong>
    and do <strong>NOT</strong> constitute medical advice, diagnosis, or treatment.<br><br>
    Always consult a qualified healthcare professional for medical decisions.
    Do not use this tool as a substitute for professional medical care.
  </div>
</div>
""", unsafe_allow_html=True)
            col1, col2, col3 = st.columns([2, 1, 2])
            with col2:
                if st.button("✓  I Understand", use_container_width=True, type="primary"):
                    st.session_state["disclaimer_accepted"] = True
                    st.rerun()
        st.stop()


# ─────────────────────────────────────────────────────────────────────────────
# Page: Upload & Analyze
# ─────────────────────────────────────────────────────────────────────────────

def page_upload():
    st.markdown('<div class="page-title">📤 Upload & Analyze</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Upload your blood test report and enter patient context for a personalized AI analysis.</div>', unsafe_allow_html=True)

    if not api_key:
        st.error("❌ No API key found. Add OPENROUTER_API_KEY to your .env file.")
        return

    # ── Patient Context ──────────────────────────────────────────────────────
    with st.expander("👤 Patient Context (optional but recommended)", expanded=True):
        c1, c2, c3 = st.columns(3)
        with c1:
            name = st.text_input("Full Name", placeholder="Jane Doe")
        with c2:
            age = st.number_input("Age", min_value=1, max_value=120, value=None, placeholder="e.g. 35")
        with c3:
            sex = st.selectbox("Biological Sex", ["", "Female", "Male", "Other / Prefer not to say"])
        symptoms   = st.text_area("Current Symptoms", placeholder="e.g. fatigue, dizziness, headaches", height=70)
        medications= st.text_area("Current Medications / Supplements", placeholder="e.g. Metformin 500mg, Vitamin D3", height=70)

    patient_info = dict(name=name, age=int(age) if age else None, sex=sex,
                        symptoms=symptoms, medications=medications)

    # ── File Upload ──────────────────────────────────────────────────────────
    st.markdown("### 📎 Upload Report")
    col_l, col_r = st.columns([1, 1])
    with col_l:
        file_type = st.radio("File format:", ["PDF", "Image (JPG/PNG)"], horizontal=True)

    uploaded_file = None
    if file_type == "PDF":
        uploaded_file = st.file_uploader("Choose PDF", type=["pdf"], label_visibility="collapsed")
    else:
        uploaded_file = st.file_uploader("Choose image", type=["jpg","jpeg","png"], label_visibility="collapsed")

    if uploaded_file is None:
        st.markdown("""
<div class="intel-card" style="text-align:center;color:#475569;padding:48px">
  <div style="font-size:3rem">📋</div>
  <div style="margin-top:8px">Upload your blood test report above to begin</div>
</div>""", unsafe_allow_html=True)
        return

    # ── Preview ───────────────────────────────────────────────────────────────
    preview_col, _ = st.columns([1, 1])
    with preview_col:
        if file_type != "PDF":
            img = Image.open(uploaded_file)
            st.image(img, caption="Uploaded Report", use_column_width=True)
            uploaded_file.seek(0)
        else:
            st.success(f"✅ PDF uploaded: **{uploaded_file.name}** ({uploaded_file.size // 1024} KB)")

    # ── Analyze Button ────────────────────────────────────────────────────────
    st.markdown("<br>", unsafe_allow_html=True)
    if st.button("🔬  Analyze Report", type="primary", use_container_width=True):
        _run_analysis(uploaded_file, file_type, patient_info)


def _run_analysis(uploaded_file, file_type: str, patient_info: dict):
    """Extract text, run pipeline, extract params, save to DB, navigate to dashboard."""

    progress_bar = st.progress(0, text="Preparing...")
    steps_ph = st.empty()
    status_ph = st.empty()

    # Step 1: Extract text
    progress_bar.progress(10, text="Extracting report content...")
    report_text = None
    raw_image = None

    with tempfile.NamedTemporaryFile(delete=False,
                                     suffix=".pdf" if file_type == "PDF" else ".png") as tmp:
        tmp.write(uploaded_file.getvalue())
        tmp_path = tmp.name

    try:
        if file_type == "PDF":
            with open(tmp_path, "rb") as f:
                report_text = extract_text_from_pdf(f)
            if not report_text:
                st.error("❌ Could not extract text from PDF. Try uploading as an image.")
                return
        else:
            raw_image = Image.open(tmp_path)
            # Convert image to text via vision model
            status_ph.info("🖼️ Running vision model on image...")
            b64 = image_to_base64(raw_image)
            vision_resp = client.chat.completions.create(
                model="openai/gpt-4o-mini",
                messages=[{"role": "user", "content": [
                    {"type": "text", "text": "Extract all text from this blood test report image verbatim, preserving structure."},
                    {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}}
                ]}],
            )
            report_text = vision_resp.choices[0].message.content
            status_ph.empty()

        progress_bar.progress(25, text="Running multi-agent analysis pipeline...")

        # Step 2: Agent pipeline
        pipeline_result = analyze_with_agents(report_text, patient_info, steps_ph)

        progress_bar.progress(70, text="Extracting structured parameters...")

        # Step 3: Structured extraction
        parameters = extract_parameters(
            pipeline_result["analyst"] + "\n\n" + report_text[:3000],
            client
        )
        risk = compute_risk_score(parameters)

        progress_bar.progress(90, text="Saving report to history...")

        # Step 4: Save to DB
        report_id = db.save_report(
            patient_name   = patient_info.get("name", ""),
            patient_age    = patient_info.get("age"),
            patient_sex    = patient_info.get("sex", ""),
            symptoms       = patient_info.get("symptoms", ""),
            medications    = patient_info.get("medications", ""),
            raw_text       = report_text,
            analysis_text  = pipeline_result["analyst"],
            recommendations= pipeline_result["advisor"],
            risk_score     = risk["score"],
            risk_level     = risk["level"],
            parameters     = parameters,
        )

        # Step 5: Store in session and navigate
        st.session_state["current_report"] = {
            "id":           report_id,
            "patient_info": patient_info,
            "report_text":  report_text,
            "pipeline":     pipeline_result,
            "parameters":   parameters,
            "risk":         risk,
        }
        st.session_state["active_page"] = "📊 Dashboard"

        progress_bar.progress(100, text="✅ Analysis complete!")
        time.sleep(0.5)
        st.rerun()

    finally:
        if os.path.exists(tmp_path):
            os.unlink(tmp_path)


# ─────────────────────────────────────────────────────────────────────────────
# Page: Dashboard
# ─────────────────────────────────────────────────────────────────────────────

def page_dashboard():
    st.markdown('<div class="page-title">📊 Analysis Dashboard</div>', unsafe_allow_html=True)

    report = st.session_state.get("current_report")
    if not report:
        st.info("📤 No analysis loaded. Go to **Upload & Analyze** to get started.")
        return

    pi       = report["patient_info"]
    params   = report["parameters"]
    risk     = report["risk"]
    pipeline = report["pipeline"]

    # ── Header: patient + score ───────────────────────────────────────────────
    col_patient, col_gauge = st.columns([1, 1])
    with col_patient:
        st.markdown(f"""
<div class="intel-card">
  <div style="color:#63b3ed;font-weight:700;font-size:1.1rem">👤 Patient Information</div>
  <div style="margin-top:12px;color:#e2e8f0">
    <b>Name:</b> {pi.get('name') or '—'}<br>
    <b>Age:</b> {pi.get('age') or '—'} &nbsp;&nbsp; <b>Sex:</b> {pi.get('sex') or '—'}<br>
    <b>Symptoms:</b> {pi.get('symptoms') or 'None reported'}<br>
    <b>Medications:</b> {pi.get('medications') or 'None reported'}
  </div>
  <div style="margin-top:12px;color:#64748b;font-size:0.8rem">
    Report ID #{report['id']} · {datetime.now().strftime('%Y-%m-%d %H:%M')}
  </div>
</div>""", unsafe_allow_html=True)

    with col_gauge:
        st.plotly_chart(make_gauge(risk["score"], risk["level"]),
                         use_container_width=True, config={"displayModeBar": False})

    # ── Summary counts ────────────────────────────────────────────────────────
    if params:
        counts = {"normal":0,"borderline":0,"abnormal":0,"unknown":0}
        for p in params:
            counts[p.get("status","unknown")] = counts.get(p.get("status","unknown"),0) + 1

        c1, c2, c3, c4 = st.columns(4)
        for col, (status, label, icon) in zip(
            [c1, c2, c3, c4],
            [("normal","Normal","✅"),("borderline","Borderline","⚠️"),
             ("abnormal","Abnormal","🔴"),("unknown","Unknown","❓")]
        ):
            with col:
                st.markdown(f"""
<div class="metric-{status}">
  <div style="font-size:2rem;font-weight:700">{counts[status]}</div>
  <div style="font-size:0.85rem;margin-top:4px">{icon} {label}</div>
</div>""", unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

    # ── Tab layout ────────────────────────────────────────────────────────────
    tab_params, tab_chart, tab_analysis, tab_research, tab_recs = st.tabs([
        "🧪 Parameters", "📈 Charts", "🔬 Analysis", "📚 Research", "💡 Recommendations"
    ])

    with tab_params:
        if not params:
            st.info("No structured parameters could be extracted from this report.")
        else:
            # Search / filter
            search = st.text_input("🔍 Search parameters", placeholder="e.g. hemoglobin, glucose...")
            filter_status = st.multiselect("Filter by status", ["normal","borderline","abnormal","unknown"],
                                            default=["borderline","abnormal"])
            filtered = [p for p in params
                        if (not search or search.lower() in p.get("name","").lower())
                        and (not filter_status or p.get("status","unknown") in filter_status)]

            rows = "".join(f"""
<tr>
  <td><b>{p.get('name','')}</b></td>
  <td>{p.get('value','')}</td>
  <td style="color:#94a3b8">{p.get('unit','')}</td>
  <td style="color:#64748b">{p.get('reference_range','—')}</td>
  <td>{status_badge(p.get('status','unknown'))}</td>
</tr>""" for p in filtered)

            st.markdown(f"""
<table class="param-table">
  <thead><tr>
    <th>Parameter</th><th>Value</th><th>Unit</th><th>Reference Range</th><th>Status</th>
  </tr></thead>
  <tbody>{rows}</tbody>
</table>
""", unsafe_allow_html=True)

    with tab_chart:
        fig = make_parameter_chart(params)
        if fig:
            st.info("💡 Blue shaded region = normal reference range · Diamond = your value")
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})

            # System breakdown pie if we have system data
            systems = risk.get("systems", {})
            if systems:
                sys_names  = list(systems.keys())
                sys_issues = [systems[s]["abnormal"] + systems[s]["borderline"] for s in sys_names]
                if any(v > 0 for v in sys_issues):
                    pie = px.pie(
                        names=sys_names, values=sys_issues,
                        title="Issue Distribution by Body System",
                        color_discrete_sequence=px.colors.sequential.Plasma_r,
                        hole=0.45,
                    )
                    pie.update_layout(
                        paper_bgcolor="rgba(0,0,0,0)",
                        plot_bgcolor="rgba(0,0,0,0)",
                        font_color="#e2e8f0",
                        title_font_color="#63b3ed",
                        legend_font_color="#e2e8f0",
                        height=380,
                        margin=dict(l=0,r=0,t=40,b=0),
                    )
                    st.plotly_chart(pie, use_container_width=True, config={"displayModeBar":False})
        else:
            st.info("Not enough numeric data to visualize. Make sure reference ranges are included in your report.")

    with tab_analysis:
        st.markdown(f"""<div class="intel-card">{pipeline['analyst']}</div>""", unsafe_allow_html=True)

    with tab_research:
        st.markdown(f"""<div class="intel-card">{pipeline['researcher']}</div>""", unsafe_allow_html=True)

    with tab_recs:
        st.markdown(f"""<div class="intel-card">{pipeline['advisor']}</div>""", unsafe_allow_html=True)

    # ── PDF Download ──────────────────────────────────────────────────────────
    st.markdown("---")
    pdf_bytes = generate_pdf_report(
        patient_name   = pi.get("name",""),
        patient_age    = pi.get("age"),
        patient_sex    = pi.get("sex",""),
        symptoms       = pi.get("symptoms",""),
        medications    = pi.get("medications",""),
        parameters     = params,
        analysis_text  = pipeline["analyst"],
        recommendations= pipeline["advisor"],
        risk_score     = risk["score"],
        risk_level     = risk["level"],
    )
    st.download_button(
        label="📥  Download PDF Report",
        data=pdf_bytes,
        file_name=f"IntelliBlood_Report_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
        mime="application/pdf",
        use_container_width=True,
        type="primary",
    )


# ─────────────────────────────────────────────────────────────────────────────
# Page: History
# ─────────────────────────────────────────────────────────────────────────────

def page_history():
    st.markdown('<div class="page-title">📅 Report History</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">All previously analyzed reports stored locally on this device.</div>', unsafe_allow_html=True)

    reports = db.get_all_reports()
    if not reports:
        st.markdown("""
<div class="intel-card" style="text-align:center;color:#475569;padding:48px">
  <div style="font-size:3rem">📭</div>
  <div style="margin-top:8px">No reports yet. Upload and analyze a report to see it here.</div>
</div>""", unsafe_allow_html=True)
        return

    for r in reports:
        score = r.get("risk_score", 0) or 0
        level = r.get("risk_level", "—")
        color = "#22c55e" if score >= 70 else "#eab308" if score >= 40 else "#ef4444"

        col_info, col_score, col_actions = st.columns([3, 1, 1])
        with col_info:
            st.markdown(f"""
<div class="intel-card" style="padding:16px">
  <div style="font-weight:700;color:#e2e8f0">
    {'👤 ' + r['patient_name'] if r.get('patient_name') else '🩸 Anonymous'}
    <span style="color:#64748b;font-weight:400;font-size:0.85rem;margin-left:8px">
      #{r['id']} · {r.get('created_at','')}
    </span>
  </div>
  <div style="color:#94a3b8;font-size:0.85rem;margin-top:4px">
    Age: {r.get('patient_age') or '—'} · Sex: {r.get('patient_sex') or '—'}
  </div>
</div>""", unsafe_allow_html=True)

        with col_score:
            st.markdown(f"""
<div class="intel-card" style="text-align:center;padding:16px">
  <div style="font-size:1.6rem;font-weight:700;color:{color}">{int(score)}</div>
  <div style="font-size:0.75rem;color:#94a3b8">{level}</div>
</div>""", unsafe_allow_html=True)

        with col_actions:
            st.markdown("<div style='height:8px'></div>", unsafe_allow_html=True)
            if st.button("Load", key=f"load_{r['id']}", use_container_width=True):
                full = db.get_report_by_id(r["id"])
                if full:
                    st.session_state["current_report"] = {
                        "id":          full["id"],
                        "patient_info": {
                            "name":        full.get("patient_name",""),
                            "age":         full.get("patient_age"),
                            "sex":         full.get("patient_sex",""),
                            "symptoms":    full.get("symptoms",""),
                            "medications": full.get("medications",""),
                        },
                        "report_text":  full.get("raw_text",""),
                        "pipeline": {
                            "analyst":    full.get("analysis_text",""),
                            "researcher": "",
                            "advisor":    full.get("recommendations",""),
                        },
                        "parameters":   full.get("parameters",[]),
                        "risk":         {"score": full.get("risk_score",0),
                                         "level": full.get("risk_level",""),
                                         "systems":{}},
                    }
                    st.session_state["active_page"] = "📊 Dashboard"
                    st.rerun()
            if st.button("Delete", key=f"del_{r['id']}", use_container_width=True):
                db.delete_report(r["id"])
                st.rerun()


# ─────────────────────────────────────────────────────────────────────────────
# Page: Chat
# ─────────────────────────────────────────────────────────────────────────────

def page_chat():
    st.markdown('<div class="page-title">💬 Follow-Up Chat</div>', unsafe_allow_html=True)
    st.markdown('<div class="page-subtitle">Ask follow-up questions about your blood test results.</div>', unsafe_allow_html=True)

    report = st.session_state.get("current_report")
    if not report:
        st.info("📊 Analyze a report first, then come back to chat about your results.")
        return

    if not api_key:
        st.error("❌ No API key configured.")
        return

    # Initialize chat history
    if "chat_messages" not in st.session_state:
        st.session_state["chat_messages"] = []
        # Seed with context-aware system message
        pi = report["patient_info"]
        ctx = f"Patient: {pi.get('name') or 'Unknown'}, Age: {pi.get('age') or 'N/A'}, Sex: {pi.get('sex') or 'N/A'}"
        st.session_state["_chat_system"] = (
            "You are IntelliBlood's medical AI assistant. Answer questions specifically about the user's blood test findings below.\n"
            "Be clear, accurate, empathetic, and always remind the user to consult a healthcare professional for medical decisions.\n\n"
            f"PATIENT CONTEXT: {ctx}\n\n"
            f"ANALYSIS SUMMARY:\n{report['pipeline'].get('analyst','')[:3000]}\n\n"
            f"HEALTH SCORE: {report['risk'].get('score',0)}/100 ({report['risk'].get('level','')})"
        )

    # Display chat history
    chat_container = st.container()
    with chat_container:
        for msg in st.session_state["chat_messages"]:
            role_class = "chat-user" if msg["role"] == "user" else "chat-ai"
            icon = "🧑" if msg["role"] == "user" else "🩸"
            st.markdown(f'<div class="{role_class}">{icon} {msg["content"]}</div>',
                        unsafe_allow_html=True)

    # Suggested questions
    if not st.session_state["chat_messages"]:
        st.markdown("**💡 Suggested questions:**")
        suggestions = [
            "What does my hemoglobin level mean?",
            "Should I be worried about my abnormal results?",
            "What foods should I eat based on my results?",
            "When should I retest my blood?",
        ]
        cols = st.columns(2)
        for i, q in enumerate(suggestions):
            with cols[i % 2]:
                if st.button(q, key=f"suggest_{i}", use_container_width=True):
                    st.session_state["chat_messages"].append({"role": "user", "content": q})
                    _send_chat(q, report)
                    st.rerun()

    # Input
    st.markdown("<br>", unsafe_allow_html=True)
    with st.form("chat_form", clear_on_submit=True):
        user_input = st.text_input("Your question:", placeholder="Ask anything about your results...",
                                    label_visibility="collapsed")
        sent = st.form_submit_button("Send →", use_container_width=True, type="primary")

    if sent and user_input.strip():
        st.session_state["chat_messages"].append({"role": "user", "content": user_input})
        _send_chat(user_input, report)
        st.rerun()

    if st.session_state["chat_messages"]:
        if st.button("🗑️  Clear Chat", use_container_width=False):
            st.session_state["chat_messages"] = []
            st.rerun()


def _send_chat(user_msg: str, report: dict):
    system = st.session_state.get("_chat_system", "You are a helpful medical AI assistant.")
    history = [{"role": m["role"], "content": m["content"]}
               for m in st.session_state["chat_messages"]]

    messages = [{"role": "system", "content": system}] + history

    try:
        resp = client.chat.completions.create(
            model="openai/gpt-4o-mini",
            messages=messages,
            max_tokens=600,
            temperature=0.5,
        )
        reply = resp.choices[0].message.content.strip()
    except Exception as e:
        reply = f"⚠️ Error: {str(e)}"

    st.session_state["chat_messages"].append({"role": "assistant", "content": reply})


# ─────────────────────────────────────────────────────────────────────────────
# App Entry Point
# ─────────────────────────────────────────────────────────────────────────────

def main():
    # Disclaimer gate
    maybe_show_disclaimer()

    # Sidebar navigation
    with st.sidebar:
        st.markdown("""
<div style="text-align:center;padding:16px 0">
  <div style="font-size:2rem">🩸</div>
  <div style="font-weight:700;font-size:1.2rem;color:#63b3ed">IntelliBlood</div>
  <div style="color:#475569;font-size:0.75rem">AI Blood Test Analyzer</div>
</div>
""", unsafe_allow_html=True)
        st.markdown("---")

        pages = ["📤 Upload & Analyze", "📊 Dashboard", "📅 History", "💬 Chat"]
        active = st.session_state.get("active_page", pages[0])
        page = st.radio("Navigation", pages, index=pages.index(active), label_visibility="collapsed")
        st.session_state["active_page"] = page

        st.markdown("---")
        # API status
        if api_key:
            st.success("✅ API Connected")
        else:
            st.error("❌ No API Key")

        # Current report badge
        if st.session_state.get("current_report"):
            r = st.session_state["current_report"]
            score = r["risk"]["score"]
            level = r["risk"]["level"]
            color = "#22c55e" if score >= 70 else "#eab308" if score >= 40 else "#ef4444"
            st.markdown(f"""
<div style="background:rgba(30,41,59,0.8);border:1px solid rgba(99,179,237,0.2);
            border-radius:10px;padding:12px;margin-top:8px">
  <div style="color:#94a3b8;font-size:0.75rem">Current Report</div>
  <div style="color:{color};font-weight:700;font-size:1.3rem">{int(score)}/100</div>
  <div style="color:#64748b;font-size:0.8rem">{level}</div>
</div>""", unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("""
<div style="color:#475569;font-size:0.7rem;text-align:center">
  ⚠️ For educational use only.<br>Not a substitute for medical advice.
</div>""", unsafe_allow_html=True)

    # Route pages
    if page == "📤 Upload & Analyze":
        page_upload()
    elif page == "📊 Dashboard":
        page_dashboard()
    elif page == "📅 History":
        page_history()
    elif page == "💬 Chat":
        page_chat()


if __name__ == "__main__":
    main()
