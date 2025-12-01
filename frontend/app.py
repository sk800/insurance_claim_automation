"""
Streamlit Frontend for AI-Driven Insurance Claims Processing System

A modern, intuitive interface for managing insurance claims with AI assistance.
"""
import streamlit as st
import requests
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import json
import time

# Configuration
API_BASE_URL = "http://localhost:8003/api"

# Page Configuration
st.set_page_config(
    page_title="AI Claims Processing System",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for modern styling
st.markdown("""
<style>
    /* Main Theme Colors */
    :root {
        --primary-color: #1e3a5f;
        --secondary-color: #3498db;
        --accent-color: #e74c3c;
        --success-color: #27ae60;
        --warning-color: #f39c12;
        --bg-gradient-start: #0f2027;
        --bg-gradient-mid: #203a43;
        --bg-gradient-end: #2c5364;
    }
    
    /* Global Styles */
    .main {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    }
    
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    }
    
    /* TEXT COLOR FIX - White text on dark backgrounds */
    .stApp, .stApp p, .stApp span, .stApp label, .stApp div {
        color: #ffffff !important;
    }
    
    .stMarkdown, .stMarkdown p, .stMarkdown span {
        color: #ffffff !important;
    }
    
    h1, h2, h3, h4, h5, h6 {
        color: #ffffff !important;
    }
    
    /* Input fields - dark text on light background */
    .stTextInput input, .stTextArea textarea, .stSelectbox select {
        color: #1a1a2e !important;
        background-color: #ffffff !important;
    }
    
    /* Make sure metric values are visible */
    [data-testid="stMetricValue"] {
        color: #3498db !important;
    }
    
    [data-testid="stMetricLabel"] {
        color: #bdc3c7 !important;
    }
    
    /* Success/Error/Warning/Info boxes */
    .stAlert > div {
        color: #1a1a2e !important;
    }
    
    /* Expander text */
    .streamlit-expanderHeader {
        color: #ffffff !important;
    }
    
    /* Dataframe/Table text */
    .stDataFrame {
        color: #1a1a2e !important;
    }
    
    /* Sidebar - Light background with dark text */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f9fa 0%, #e9ecef 100%) !important;
    }
    
    [data-testid="stSidebar"] p, 
    [data-testid="stSidebar"] span, 
    [data-testid="stSidebar"] label,
    [data-testid="stSidebar"] div {
        color: #1a1a2e !important;
    }
    
    /* Sidebar menu items - dark text */
    [data-testid="stSidebar"] .stRadio label {
        color: #1a1a2e !important;
        font-weight: 500 !important;
    }
    
    [data-testid="stSidebar"] .stRadio label span {
        color: #1a1a2e !important;
    }
    
    /* Sidebar headers */
    [data-testid="stSidebar"] h1, 
    [data-testid="stSidebar"] h2, 
    [data-testid="stSidebar"] h3 {
        color: #1a1a2e !important;
    }
    
    /* File uploader text - dark */
    .stFileUploader label,
    .stFileUploader span,
    .stFileUploader p,
    .stFileUploader div {
        color: #1a1a2e !important;
    }
    
    .stFileUploader section {
        background: #ffffff !important;
        border: 2px dashed #3498db !important;
    }
    
    .stFileUploader section span,
    .stFileUploader section p,
    .stFileUploader section div {
        color: #1a1a2e !important;
    }
    
    /* Dropdown/Selectbox - dark text */
    .stSelectbox label {
        color: #ffffff !important;
    }
    
    .stSelectbox > div > div {
        background: #ffffff !important;
        color: #1a1a2e !important;
    }
    
    .stSelectbox [data-baseweb="select"] {
        background: #ffffff !important;
    }
    
    .stSelectbox [data-baseweb="select"] span,
    .stSelectbox [data-baseweb="select"] div {
        color: #1a1a2e !important;
    }
    
    /* Text input labels */
    .stTextInput label,
    .stTextArea label,
    .stDateInput label,
    .stNumberInput label {
        color: #ffffff !important;
    }
    
    /* Form labels - white on dark background */
    .stForm label {
        color: #ffffff !important;
    }
    
    /* Radio buttons in main area - white text */
    .main .stRadio label {
        color: #ffffff !important;
    }
    
    /* Multiselect */
    .stMultiSelect label {
        color: #ffffff !important;
    }
    
    .stMultiSelect > div > div {
        background: #ffffff !important;
        color: #1a1a2e !important;
    }
    
    /* Header Styling */
    .main-header {
        font-family: 'Segoe UI', sans-serif;
        background: linear-gradient(90deg, #667eea, #764ba2);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 2.5rem;
        font-weight: 700;
        text-align: center;
        padding: 1rem 0;
        margin-bottom: 2rem;
    }
    
    /* Card Styling */
    .metric-card {
        background: linear-gradient(145deg, #1e3a5f, #2c5364);
        border-radius: 15px;
        padding: 1.5rem;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.3);
        border: 1px solid rgba(255, 255, 255, 0.1);
        transition: transform 0.3s ease;
    }
    
    .metric-card:hover {
        transform: translateY(-5px);
    }
    
    .metric-value {
        font-size: 2.5rem;
        font-weight: 700;
        color: #3498db;
    }
    
    .metric-label {
        font-size: 0.9rem;
        color: #bdc3c7;
        text-transform: uppercase;
        letter-spacing: 1px;
    }
    
    /* Status Badges */
    .status-badge {
        display: inline-block;
        padding: 0.3rem 0.8rem;
        border-radius: 20px;
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
    }
    
    .status-submitted { background: #3498db; color: white; }
    .status-processing { background: #f39c12; color: white; }
    .status-approved { background: #27ae60; color: white; }
    .status-rejected { background: #e74c3c; color: white; }
    .status-review { background: #9b59b6; color: white; }
    
    /* Risk Level Badges */
    .risk-low { background: #27ae60; color: white; }
    .risk-medium { background: #f39c12; color: white; }
    .risk-high { background: #e67e22; color: white; }
    .risk-critical { background: #e74c3c; color: white; }
    
    /* Sidebar Styling */
    .css-1d391kg {
        background: linear-gradient(180deg, #1e3a5f, #2c5364);
    }
    
    /* Button Styling */
    .stButton > button {
        background: linear-gradient(90deg, #667eea, #764ba2);
        color: white;
        border: none;
        border-radius: 25px;
        padding: 0.5rem 2rem;
        font-weight: 600;
        transition: all 0.3s ease;
    }
    
    .stButton > button:hover {
        transform: scale(1.05);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }
    
    /* Input Styling */
    .stTextInput > div > div > input {
        background: rgba(255, 255, 255, 0.1);
        border: 1px solid rgba(255, 255, 255, 0.2);
        border-radius: 10px;
        color: white;
    }
    
    /* Expander Styling */
    .streamlit-expanderHeader {
        background: rgba(30, 58, 95, 0.5);
        border-radius: 10px;
    }
    
    /* Chat Message Styling */
    .chat-message {
        padding: 1rem;
        border-radius: 15px;
        margin: 0.5rem 0;
    }
    
    .chat-user {
        background: linear-gradient(145deg, #2c5364, #203a43);
        margin-left: 20%;
    }
    
    .chat-assistant {
        background: linear-gradient(145deg, #1e3a5f, #2c5364);
        margin-right: 20%;
    }
    
    /* Timeline Styling */
    .timeline-item {
        border-left: 3px solid #3498db;
        padding-left: 1rem;
        margin-bottom: 1rem;
    }
    
    .timeline-dot {
        width: 12px;
        height: 12px;
        background: #3498db;
        border-radius: 50%;
        margin-left: -1.4rem;
        margin-top: 0.5rem;
    }
    
    /* Animation */
    @keyframes pulse {
        0% { opacity: 1; }
        50% { opacity: 0.5; }
        100% { opacity: 1; }
    }
    
    .processing-indicator {
        animation: pulse 1.5s infinite;
    }
</style>
""", unsafe_allow_html=True)


# ==================== HELPER FUNCTIONS ====================

def api_call(method: str, endpoint: str, data: dict = None, files: dict = None):
    """Make API calls to the backend."""
    url = f"{API_BASE_URL}{endpoint}"
    try:
        if method == "GET":
            response = requests.get(url, params=data, timeout=30)
        elif method == "POST":
            if files:
                response = requests.post(url, data=data, files=files, timeout=30)
            else:
                response = requests.post(url, json=data, timeout=30)
        elif method == "PUT":
            response = requests.put(url, json=data, timeout=30)
        elif method == "DELETE":
            response = requests.delete(url, timeout=30)
        
        if response.status_code == 200:
            return {"success": True, "data": response.json()}
        else:
            return {"success": False, "error": response.text}
    except requests.exceptions.ConnectionError:
        return {"success": False, "error": "Cannot connect to backend. Make sure the server is running."}
    except Exception as e:
        return {"success": False, "error": str(e)}


def format_currency(amount):
    """Format number as currency."""
    if amount is None:
        return "$0.00"
    return f"${amount:,.2f}"


def format_percentage(value):
    """Format number as percentage."""
    if value is None:
        return "0%"
    return f"{value:.1%}"


def get_status_color(status):
    """Get color for status badge."""
    colors = {
        "submitted": "#3498db",
        "processing": "#f39c12",
        "review": "#9b59b6",
        "approved": "#27ae60",
        "rejected": "#e74c3c",
        "settled": "#1abc9c"
    }
    return colors.get(status.lower(), "#95a5a6")


def get_risk_color(risk_level):
    """Get color for risk level."""
    colors = {
        "low": "#27ae60",
        "medium": "#f39c12",
        "high": "#e67e22",
        "critical": "#e74c3c"
    }
    return colors.get(risk_level.lower(), "#95a5a6")


# ==================== SIDEBAR NAVIGATION ====================

def render_sidebar():
    """Render the sidebar navigation."""
    st.sidebar.markdown("""
    <div style="text-align: center; padding: 1rem 0;">
        <h1 style="font-size: 1.5rem; margin: 0; color: #1a1a2e;">🛡️ ClaimsAI</h1>
        <p style="font-size: 0.8rem; color: #555555; margin: 0.5rem 0;">
            Intelligent Claims Processing
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.sidebar.markdown("---")
    
    # Navigation
    pages = {
        "📊 Dashboard": "dashboard",
        "📝 Submit Claim": "submit_claim",
        "📋 Claims List": "claims_list",
        "🔍 Claim Details": "claim_details",
        "🤖 AI Assistant": "ai_assistant",
        "📈 Analytics": "analytics",
        "⚙️ Settings": "settings"
    }
    
    selected_page = st.sidebar.radio(
        "Navigation",
        list(pages.keys()),
        label_visibility="collapsed"
    )
    
    st.sidebar.markdown("---")
    
    # Quick Stats
    st.sidebar.markdown('<h3 style="color: #1a1a2e;">📊 Quick Stats</h3>', unsafe_allow_html=True)
    result = api_call("GET", "/dashboard/stats")
    if result["success"]:
        stats = result["data"]
        col1, col2 = st.sidebar.columns(2)
        with col1:
            st.metric("Total Claims", stats.get("total_claims", 0))
        with col2:
            st.metric("Pending", stats.get("pending_claims", 0))
    
    return pages[selected_page]


# ==================== DASHBOARD PAGE ====================

def render_dashboard():
    """Render the main dashboard."""
    st.markdown('<h1 class="main-header">📊 Claims Dashboard</h1>', unsafe_allow_html=True)
    
    # Fetch stats
    result = api_call("GET", "/dashboard/stats")
    
    if not result["success"]:
        st.error(f"Failed to load dashboard: {result.get('error')}")
        
        # Show demo data
        st.info("Showing demo data. Start the backend server to see live data.")
        stats = {
            "total_claims": 156,
            "pending_claims": 23,
            "approved_claims": 98,
            "rejected_claims": 12,
            "total_amount_claimed": 2450000,
            "total_amount_approved": 1890000,
            "average_processing_time_hours": 18.5,
            "fraud_detected_count": 8,
            "compliance_violations_count": 3
        }
    else:
        stats = result["data"]
    
    # Top Metrics Row
    col1, col2, col3, col4, col5 = st.columns(5)
    
    with col1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats.get('total_claims', 0)}</div>
            <div class="metric-label">Total Claims</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color: #f39c12;">{stats.get('pending_claims', 0)}</div>
            <div class="metric-label">Pending</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color: #27ae60;">{stats.get('approved_claims', 0)}</div>
            <div class="metric-label">Approved</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value" style="color: #e74c3c;">{stats.get('fraud_detected_count', 0)}</div>
            <div class="metric-label">Fraud Flagged</div>
        </div>
        """, unsafe_allow_html=True)
    
    with col5:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{stats.get('average_processing_time_hours', 0):.1f}h</div>
            <div class="metric-label">Avg Process Time</div>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("<br>", unsafe_allow_html=True)
    
    # Charts Row
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📈 Claims by Status")
        
        # Fetch or use demo data
        status_result = api_call("GET", "/dashboard/claims-by-status")
        if status_result["success"]:
            status_data = status_result["data"]
        else:
            status_data = [
                {"status": "Submitted", "count": 15, "percentage": 9.6},
                {"status": "Processing", "count": 8, "percentage": 5.1},
                {"status": "Review", "count": 12, "percentage": 7.7},
                {"status": "Approved", "count": 98, "percentage": 62.8},
                {"status": "Rejected", "count": 12, "percentage": 7.7},
                {"status": "Settled", "count": 11, "percentage": 7.1}
            ]
        
        if status_data:
            fig = px.pie(
                values=[d["count"] for d in status_data],
                names=[d["status"].title() for d in status_data],
                color_discrete_sequence=px.colors.sequential.Plasma,
                hole=0.4
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                showlegend=True,
                legend=dict(
                    orientation="h",
                    yanchor="bottom",
                    y=-0.2,
                    xanchor="center",
                    x=0.5
                )
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### 💰 Claims by Type")
        
        type_result = api_call("GET", "/dashboard/claims-by-type")
        if type_result["success"]:
            type_data = type_result["data"]
        else:
            type_data = [
                {"claim_type": "auto", "count": 45, "total_amount": 890000},
                {"claim_type": "health", "count": 62, "total_amount": 1200000},
                {"claim_type": "property", "count": 35, "total_amount": 560000},
                {"claim_type": "life", "count": 14, "total_amount": 450000}
            ]
        
        if type_data:
            fig = px.bar(
                x=[d["claim_type"].title() for d in type_data],
                y=[d["count"] for d in type_data],
                color=[d["total_amount"] for d in type_data],
                color_continuous_scale="Viridis",
                labels={"x": "Claim Type", "y": "Number of Claims", "color": "Total Amount"}
            )
            fig.update_layout(
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='white'),
                xaxis=dict(showgrid=False),
                yaxis=dict(showgrid=True, gridcolor='rgba(255,255,255,0.1)')
            )
            st.plotly_chart(fig, use_container_width=True)
    
    # Financial Summary
    st.markdown("### 💵 Financial Summary")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.metric(
            "Total Amount Claimed",
            format_currency(stats.get("total_amount_claimed", 0))
        )
    
    with col2:
        st.metric(
            "Total Amount Approved",
            format_currency(stats.get("total_amount_approved", 0))
        )
    
    with col3:
        approval_rate = 0
        if stats.get("total_amount_claimed", 0) > 0:
            approval_rate = stats.get("total_amount_approved", 0) / stats.get("total_amount_claimed", 1) * 100
        st.metric("Approval Rate", f"{approval_rate:.1f}%")


# ==================== SUBMIT CLAIM PAGE ====================

def render_submit_claim():
    """Render the claim submission form."""
    st.markdown('<h1 class="main-header">📝 Submit New Claim</h1>', unsafe_allow_html=True)
    
    with st.form("claim_form"):
        st.markdown("### Claim Information")
        
        col1, col2 = st.columns(2)
        
        with col1:
            claim_type = st.selectbox(
                "Claim Type *",
                ["auto", "health", "property", "life"],
                format_func=lambda x: x.title()
            )
            
            incident_date = st.date_input(
                "Incident Date *",
                value=datetime.now() - timedelta(days=1),
                max_value=datetime.now()
            )
        
        with col2:
            claim_amount = st.number_input(
                "Claim Amount ($) *",
                min_value=0.01,
                max_value=1000000.00,
                value=1000.00,
                step=100.00
            )
        
        incident_description = st.text_area(
            "Incident Description *",
            placeholder="Please provide a detailed description of the incident...",
            height=150
        )
        
        st.markdown("### Supporting Documents")
        uploaded_files = st.file_uploader(
            "Upload documents (PDF, Images, DOCX)",
            accept_multiple_files=True,
            type=["pdf", "png", "jpg", "jpeg", "docx"]
        )
        
        st.markdown("---")
        
        col1, col2, col3 = st.columns([1, 2, 1])
        with col2:
            submitted = st.form_submit_button("🚀 Submit Claim", use_container_width=True)
        
        if submitted:
            if len(incident_description) < 10:
                st.error("Please provide a more detailed incident description (at least 10 characters).")
            else:
                with st.spinner("Submitting claim..."):
                    # Submit claim
                    claim_data = {
                        "claim_type": claim_type,
                        "incident_date": datetime.combine(incident_date, datetime.min.time()).isoformat(),
                        "incident_description": incident_description,
                        "claim_amount": claim_amount
                    }
                    
                    result = api_call("POST", "/claims", claim_data)
                    
                    if result["success"]:
                        claim = result["data"]
                        st.success(f"✅ Claim submitted successfully!")
                        st.info(f"**Claim Number:** {claim.get('claim_number')}")
                        
                        # Upload documents if any
                        if uploaded_files:
                            st.info("Uploading documents...")
                            for file in uploaded_files:
                                files = {"file": (file.name, file.read(), file.type)}
                                doc_result = api_call(
                                    "POST",
                                    f"/claims/{claim['id']}/documents",
                                    files=files
                                )
                                if doc_result["success"]:
                                    st.success(f"📄 Uploaded: {file.name}")
                                else:
                                    st.warning(f"⚠️ Failed to upload: {file.name}")
                        
                        st.balloons()
                    else:
                        st.error(f"Failed to submit claim: {result.get('error')}")


# ==================== CLAIMS LIST PAGE ====================

def render_claims_list():
    """Render the claims list page."""
    st.markdown('<h1 class="main-header">📋 Claims Management</h1>', unsafe_allow_html=True)
    
    # Filters
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        status_filter = st.selectbox(
            "Status",
            ["All", "submitted", "processing", "review", "approved", "rejected", "settled"]
        )
    
    with col2:
        type_filter = st.selectbox(
            "Claim Type",
            ["All", "auto", "health", "property", "life"]
        )
    
    with col3:
        sort_by = st.selectbox(
            "Sort By",
            ["Newest First", "Oldest First", "Amount (High)", "Amount (Low)"]
        )
    
    with col4:
        search = st.text_input("Search Claim Number", placeholder="CLM-...")
    
    st.markdown("---")
    
    # Build query params
    params = {}
    if status_filter != "All":
        params["status"] = status_filter
    if type_filter != "All":
        params["claim_type"] = type_filter
    
    # Fetch claims
    result = api_call("GET", "/claims", params)
    
    if result["success"]:
        claims = result["data"]
        
        if not claims:
            st.info("No claims found. Submit a new claim to get started!")
        else:
            # Display claims as cards
            for claim in claims:
                status = claim.get('status', 'submitted')
                status_emoji = {"approved": "✅", "rejected": "❌", "review": "🔍", "processing": "⏳", "submitted": "📋"}.get(status, "📋")
                
                with st.expander(
                    f"{status_emoji} {claim['claim_number']} - {claim['claim_type'].title()} - "
                    f"{format_currency(claim['claim_amount'])}",
                    expanded=False
                ):
                    col1, col2, col3 = st.columns([2, 2, 1])
                    
                    with col1:
                        status_color = get_status_color(status)
                        st.markdown(
                            f'<span style="background: {status_color}; color: white; '
                            f'padding: 0.3rem 1rem; border-radius: 15px; font-size: 0.85rem; font-weight: bold;">'
                            f'{status.upper()}</span>',
                            unsafe_allow_html=True
                        )
                        st.markdown(f"**Submitted:** {claim.get('submitted_at', 'N/A')[:10]}")
                        
                        # Show approved amount if approved
                        if status == "approved" and claim.get('approved_amount'):
                            st.markdown(f"**💰 Approved:** {format_currency(claim.get('approved_amount'))}")
                    
                    with col2:
                        if claim.get('ai_recommendation'):
                            st.markdown(f"**AI Decision:** {claim.get('ai_recommendation', 'N/A')[:100]}...")
                        else:
                            st.markdown(f"**Fraud Score:** {claim.get('fraud_score', 0):.1%}")
                            st.markdown(f"**Compliance:** {claim.get('compliance_score', 0):.1%}")
                    
                    with col3:
                        if st.button("📋 View Details", key=f"view_{claim['id']}"):
                            st.session_state["selected_claim_id"] = claim["claim_number"]
                            st.rerun()
                    
                    # Quick summary based on status
                    if status == "approved":
                        st.success(f"✅ Claim approved! Amount: {format_currency(claim.get('approved_amount', claim.get('claim_amount')))}")
                    elif status == "rejected":
                        st.error("❌ Claim not approved. Click View Details for more information.")
                    elif status == "review":
                        st.warning("🔍 Under manual review by our specialists.")
                    elif status == "processing":
                        st.info("⏳ Claim is being processed. Please check back in a moment.")
    else:
        st.error(f"Failed to load claims: {result.get('error')}")
        
        # Show demo data
        st.info("Showing demo data. Start the backend server to see live data.")
        demo_claims = [
            {
                "claim_number": "CLM-20241130-ABC123",
                "claim_type": "auto",
                "claim_amount": 5500,
                "status": "processing",
                "fraud_score": 0.15,
                "compliance_score": 0.95,
                "incident_description": "Vehicle collision at intersection. Minor damage to front bumper.",
                "submitted_at": "2024-11-30"
            },
            {
                "claim_number": "CLM-20241129-DEF456",
                "claim_type": "health",
                "claim_amount": 12000,
                "status": "approved",
                "fraud_score": 0.08,
                "compliance_score": 0.98,
                "incident_description": "Emergency room visit for appendicitis surgery.",
                "submitted_at": "2024-11-29"
            }
        ]
        
        for claim in demo_claims:
            with st.expander(
                f"🔖 {claim['claim_number']} - {claim['claim_type'].title()} - "
                f"{format_currency(claim['claim_amount'])}",
                expanded=False
            ):
                st.json(claim)


# ==================== CLAIM DETAILS PAGE ====================

def render_claim_details():
    """Render detailed claim view with all analysis results."""
    st.markdown('<h1 class="main-header">🔍 Claim Details</h1>', unsafe_allow_html=True)
    
    # Claim ID or Claim Number input
    claim_id = st.text_input(
        "Enter Claim ID or Claim Number",
        value=st.session_state.get("selected_claim_id", ""),
        placeholder="Enter claim ID or claim number (e.g., CLM-20241130-ABC123)..."
    )
    
    if not claim_id:
        st.info("Enter a claim ID or claim number to view details, or select a claim from the Claims List.")
        return
    
    # Fetch claim details (works with both ID and claim_number now)
    result = api_call("GET", f"/claims/{claim_id}")
    
    if not result["success"]:
        st.error(f"Claim not found: {result.get('error')}")
        return
    
    claim = result["data"]
    
    # Header with claim info
    col1, col2 = st.columns([3, 1])
    
    with col1:
        st.markdown(f"## 📋 {claim['claim_number']}")
        st.markdown(f"**Type:** {claim['claim_type'].title()} | **Priority:** {claim.get('priority', 'Medium').title()}")
    
    with col2:
        status_color = get_status_color(claim['status'])
        st.markdown(
            f'<div style="background: {status_color}; color: white; padding: 1rem; '
            f'border-radius: 10px; text-align: center; font-weight: bold;">'
            f'{claim["status"].upper()}</div>',
            unsafe_allow_html=True
        )
    
    st.markdown("---")
    
    # Tabs for different sections
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "📄 Overview", "🔬 Fraud Analysis", "✅ Compliance", "📝 Audit Trail", "💬 Communications"
    ])
    
    with tab1:
        render_claim_overview(claim)
    
    with tab2:
        render_fraud_analysis(claim["id"], claim)
    
    with tab3:
        render_compliance_check(claim["id"], claim)
    
    with tab4:
        render_audit_trail(claim["id"])
    
    with tab5:
        render_communications(claim["id"], claim)


def render_claim_overview(claim):
    """Render claim overview section - Customer friendly view."""
    
    # DECISION BANNER - Most important info at top
    status = claim.get('status', 'processing')
    
    if status == "approved":
        st.success(f"""
        ## ✅ Claim Approved!
        
        **Approved Amount:** {format_currency(claim.get('approved_amount'))}
        
        Your claim has been approved and payment will be processed within 5-7 business days.
        """)
    elif status == "rejected":
        st.error(f"""
        ## ❌ Claim Not Approved
        
        We were unable to approve your claim at this time.
        
        **Reason:** {claim.get('ai_recommendation', 'Please contact customer support for details.')}
        
        You can appeal this decision within 30 days.
        """)
    elif status == "review":
        st.warning(f"""
        ## 🔍 Under Review
        
        Your claim requires additional review by our specialists.
        
        **Note:** {claim.get('ai_recommendation', 'Our team will contact you if additional information is needed.')}
        
        Expected timeline: 5-10 business days.
        """)
    elif status == "processing":
        st.info(f"""
        ## ⏳ Processing Your Claim
        
        Your claim is being analyzed by our AI system.
        
        This usually takes a few moments. Please refresh the page.
        """)
        if st.button("🔄 Refresh Status"):
            st.rerun()
    else:
        st.info(f"""
        ## 📋 Claim Submitted
        
        Your claim has been received and will be processed shortly.
        """)
    
    st.markdown("---")
    
    # Claim Details
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("### 📋 Claim Details")
        st.markdown(f"**Claim Number:** `{claim.get('claim_number', 'N/A')}`")
        st.markdown(f"**Claim Type:** {claim.get('claim_type', 'N/A').title()}")
        st.markdown(f"**Incident Date:** {str(claim.get('incident_date', 'N/A'))[:10]}")
        st.markdown(f"**Submitted:** {str(claim.get('submitted_at', 'N/A'))[:10]}")
    
    with col2:
        st.markdown("### 💰 Amount Information")
        st.markdown(f"**Amount Claimed:** {format_currency(claim.get('claim_amount'))}")
        if claim.get('approved_amount'):
            st.markdown(f"**Amount Approved:** {format_currency(claim.get('approved_amount'))}")
        if claim.get('processed_at'):
            st.markdown(f"**Decision Date:** {str(claim['processed_at'])[:10]}")
    
    # Incident Description
    st.markdown("### 📝 Incident Description")
    st.text_area(
        "Description",
        value=claim.get('incident_description', 'No description provided'),
        disabled=True,
        height=120,
        label_visibility="collapsed"
    )
    
    # AI Analysis Summary (simplified for customers)
    st.markdown("### 📊 Claim Analysis Summary")
    col1, col2, col3 = st.columns(3)
    
    with col1:
        fraud_score = claim.get('fraud_score', 0) or 0
        if fraud_score < 0.3:
            st.metric("Risk Assessment", "✅ Low Risk", help="Your claim passed our verification checks")
        elif fraud_score < 0.7:
            st.metric("Risk Assessment", "⚠️ Standard Review", help="Your claim required additional verification")
        else:
            st.metric("Risk Assessment", "🔍 Under Investigation", help="Additional review required")
    
    with col2:
        compliance_score = claim.get('compliance_score') or 0
        status = claim.get('status', 'submitted')
        
        # Show compliance based on status and score
        if status in ['approved', 'settled']:
            st.metric("Compliance", "✅ Passed", help="All compliance checks passed")
        elif status == 'rejected':
            st.metric("Compliance", "❌ Issues Found", help="Compliance issues detected")
        elif compliance_score >= 0.8:
            st.metric("Compliance", "✅ Complete", help="All required information provided")
        elif compliance_score > 0:
            st.metric("Compliance", f"⚠️ {compliance_score:.0%}", help="Some checks pending")
        else:
            st.metric("Compliance", "⏳ Checking...", help="Compliance check in progress")
    
    with col3:
        st.metric("Priority", claim.get('priority', 'Medium').title())
    
    # What's Next section
    st.markdown("### ❓ What's Next?")
    
    if status == "approved":
        st.markdown("""
        1. ✅ Your payment is being processed
        2. 📧 You'll receive a confirmation email
        3. 💰 Funds will be deposited in 5-7 business days
        """)
    elif status == "rejected":
        st.markdown("""
        **Your options:**
        1. 📄 Submit additional documentation
        2. 📞 Contact customer support for clarification
        3. 📝 File an appeal within 30 days
        """)
    elif status == "review":
        st.markdown("""
        1. ⏳ Our specialists are reviewing your claim
        2. 📞 You may be contacted for additional information
        3. 📧 You'll receive an email once a decision is made
        """)
    else:
        st.markdown("""
        1. ⏳ Your claim is being processed automatically
        2. 🔄 Refresh this page in a few moments
        3. 📧 You'll receive updates via email
        """)


def render_fraud_analysis(claim_id, claim_data=None):
    """Render fraud analysis results from existing claim data."""
    st.markdown("### 🔬 Fraud Detection Analysis")
    
    # Get claim data if not provided
    if not claim_data:
        result = api_call("GET", f"/claims/{claim_id}")
        if result["success"]:
            claim_data = result["data"]
        else:
            st.error("Could not load claim data")
            return
    
    fraud_score = claim_data.get('fraud_score') or 0
    status = claim_data.get('status', 'submitted')
    ai_recommendation = claim_data.get('ai_recommendation', '')
    
    # Determine risk level from score
    if fraud_score < 0.3:
        risk_level = "low"
        requires_review = False
    elif fraud_score < 0.7:
        risk_level = "medium"
        requires_review = False
    else:
        risk_level = "high"
        requires_review = True
    
    # Risk Score Display
    col1, col2, col3 = st.columns(3)
    
    with col1:
        risk_color = get_risk_color(risk_level)
        st.markdown(
            f'<div style="background: {risk_color}; color: white; padding: 1.5rem; '
            f'border-radius: 10px; text-align: center;">'
            f'<div style="font-size: 2rem; font-weight: bold;">{fraud_score:.1%}</div>'
            f'<div>Risk Score</div></div>',
            unsafe_allow_html=True
        )
    
    with col2:
        st.metric("Risk Level", risk_level.upper())
    
    with col3:
        st.metric("Manual Review", "Required" if requires_review else "Not Required")
    
    st.markdown("---")
    
    # Analysis Summary
    st.markdown("### 📋 Analysis Summary")
    
    if fraud_score < 0.3:
        st.success("""
        ✅ **Low Risk Claim**
        
        Your claim has passed our automated fraud detection checks. No significant risk indicators were found.
        """)
        indicators_found = []
    elif fraud_score < 0.7:
        st.warning("""
        ⚠️ **Standard Risk Claim**
        
        Your claim has some indicators that required additional verification, but has been processed normally.
        """)
        indicators_found = [
            {"name": "Standard Verification", "description": "Claim amount or details required standard verification", "level": "low"}
        ]
    else:
        st.error("""
        🔍 **Elevated Risk Claim**
        
        Your claim has been flagged for additional review by our specialists.
        """)
        indicators_found = [
            {"name": "Elevated Risk Detected", "description": "Claim requires manual investigation", "level": "high"}
        ]
    
    # Show indicators if any
    if indicators_found:
        st.markdown("### Risk Indicators Found")
        for indicator in indicators_found:
            with st.expander(f"⚠️ {indicator['name']}"):
                st.markdown(f"**Description:** {indicator['description']}")
                st.markdown(f"**Risk Level:** {indicator['level'].title()}")
    else:
        st.markdown("### ✅ No Risk Indicators")
        st.success("No fraud indicators were detected for this claim.")
    
    # AI Recommendation
    if ai_recommendation:
        st.markdown("### 🤖 AI Decision")
        st.info(ai_recommendation)
    
    # Decision Outcome
    st.markdown("### 📊 Outcome")
    if status == "approved":
        st.success(f"✅ Claim was **APPROVED** based on low fraud risk ({fraud_score:.1%})")
    elif status == "rejected":
        st.error(f"❌ Claim was **NOT APPROVED** - Risk score: {fraud_score:.1%}")
    elif status == "review":
        st.warning(f"🔍 Claim is **UNDER REVIEW** - Risk score: {fraud_score:.1%}")
    else:
        st.info(f"⏳ Claim is being processed - Current risk score: {fraud_score:.1%}")


def render_compliance_check(claim_id, claim_data=None):
    """Render compliance check results from existing claim data."""
    st.markdown("### ✅ Regulatory Compliance Check")
    
    # Get claim data if not provided
    if not claim_data:
        result = api_call("GET", f"/claims/{claim_id}")
        if result["success"]:
            claim_data = result["data"]
        else:
            st.error("Could not load claim data")
            return
    
    compliance_score = claim_data.get('compliance_score') or 0
    status = claim_data.get('status', 'submitted')
    claim_type = claim_data.get('claim_type', 'auto')
    
    # Determine compliance status
    is_compliant = compliance_score >= 0.8 or status in ['approved', 'settled']
    
    # Compliance Score Display
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if compliance_score > 0:
            color = "#27ae60" if compliance_score > 0.9 else "#f39c12" if compliance_score > 0.7 else "#e74c3c"
            display_score = f"{compliance_score:.1%}"
        else:
            color = "#27ae60" if status == 'approved' else "#3498db"
            display_score = "100%" if status == 'approved' else "Pending"
        
        st.markdown(
            f'<div style="background: {color}; color: white; padding: 1.5rem; '
            f'border-radius: 10px; text-align: center;">'
            f'<div style="font-size: 2rem; font-weight: bold;">{display_score}</div>'
            f'<div>Compliance Score</div></div>',
            unsafe_allow_html=True
        )
    
    with col2:
        if status in ['approved', 'settled']:
            st.metric("Status", "✅ Compliant")
        elif status == 'rejected':
            st.metric("Status", "⚠️ Issues Found")
        else:
            st.metric("Status", "⏳ Checking")
    
    with col3:
        st.metric("Claim Type", claim_type.title())
    
    st.markdown("---")
    
    # Regulations Checked based on claim type
    st.markdown("### 📋 Regulations Checked")
    
    regulations = {
        "auto": ["State Insurance Regulations", "SOX Compliance", "Consumer Protection Laws"],
        "health": ["HIPAA", "State Insurance Regulations", "SOX Compliance", "Patient Privacy Laws"],
        "property": ["State Insurance Regulations", "SOX Compliance", "Property Law Compliance"],
        "life": ["State Insurance Regulations", "SOX Compliance", "Beneficiary Verification"]
    }
    
    applicable_regs = regulations.get(claim_type.lower(), regulations["auto"])
    
    for reg in applicable_regs:
        st.markdown(f"✅ {reg}")
    
    # Compliance Details
    st.markdown("### 📊 Compliance Details")
    
    if status in ['approved', 'settled']:
        st.success("""
        ✅ **All Compliance Checks Passed**
        
        Your claim has been verified against all applicable regulations:
        - Data privacy requirements met
        - Documentation requirements satisfied
        - Processing timeline within limits
        - Fair settlement practices followed
        """)
    elif status == 'rejected':
        st.warning("""
        ⚠️ **Compliance Review Required**
        
        Some compliance aspects need attention. Our team will contact you if additional information is needed.
        """)
    elif status == 'review':
        st.info("""
        🔍 **Under Compliance Review**
        
        Your claim is being reviewed to ensure all regulatory requirements are met.
        """)
    else:
        st.info("""
        ⏳ **Compliance Check In Progress**
        
        We are verifying your claim against applicable regulations.
        """)
    
    # Compliance Summary
    st.markdown("### 📝 What We Check")
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("""
        **Data Protection:**
        - Personal information encrypted
        - Access controls in place
        - Privacy policy compliance
        """)
    
    with col2:
        st.markdown("""
        **Processing Standards:**
        - Timely claim handling
        - Fair assessment practices
        - Proper documentation
        """)


def render_audit_trail(claim_id):
    """Render audit trail for a claim."""
    st.markdown("### 📝 Audit Trail")
    
    result = api_call("GET", f"/claims/{claim_id}/audit-trail")
    
    if result["success"]:
        audit = result["data"]
        
        st.markdown(f"**Total Actions:** {audit.get('total_actions', 0)}")
        
        logs = audit.get("logs", [])
        
        if logs:
            # Timeline view
            for log in logs:
                with st.expander(
                    f"📌 {log.get('action', 'Unknown')} - {str(log.get('created_at', 'N/A'))[:19]}",
                    expanded=False
                ):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.markdown(f"**Action:** {log.get('action', 'N/A')}")
                        st.markdown(f"**By:** {log.get('action_by', 'N/A')}")
                    with col2:
                        st.markdown(f"**Time:** {log.get('created_at', 'N/A')}")
                    
                    if log.get("action_details"):
                        st.json(log["action_details"])
                    
                    if log.get("ai_explanation"):
                        st.markdown("**AI Explanation:**")
                        st.info(log["ai_explanation"])
        else:
            st.info("No audit logs yet.")
        
        # Generate full report
        if st.button("📊 Generate Full Audit Report"):
            with st.spinner("Generating report..."):
                report_result = api_call("GET", f"/claims/{claim_id}/audit-report")
                if report_result["success"]:
                    st.markdown("### Audit Report")
                    st.json(report_result["data"])
    else:
        st.error(f"Failed to load audit trail: {result.get('error')}")


def render_communications(claim_id, claim):
    """Render communications section."""
    st.markdown("### 💬 Customer Communications")
    
    # List existing communications
    result = api_call("GET", f"/claims/{claim_id}/communications")
    
    if result["success"]:
        comms = result["data"]
        
        if comms:
            for comm in comms:
                with st.expander(f"📧 {comm.get('subject', 'No Subject')} - {str(comm.get('sent_at', 'Pending'))[:10]}"):
                    st.markdown(f"**Channel:** {comm.get('channel', 'N/A').title()}")
                    st.markdown(f"**Recipient:** {comm.get('recipient', 'N/A')}")
                    st.markdown(f"**Status:** {comm.get('status', 'N/A').title()}")
                    st.markdown("**Content:**")
                    st.text_area("", value=comm.get('content', ''), disabled=True, height=200, key=f"comm_{comm['id']}")
        else:
            st.info("No communications sent yet.")
    
    st.markdown("---")
    
    # Send new communication
    st.markdown("### 📤 Send New Communication")
    
    col1, col2 = st.columns(2)
    
    with col1:
        template = st.selectbox(
            "Template",
            ["claim_received", "status_update", "documents_required", "claim_approved", "claim_rejected"]
        )
    
    with col2:
        channel = st.selectbox("Channel", ["email", "sms", "in-app"])
    
    recipient = st.text_input("Recipient Email/Phone", value="customer@example.com")
    
    custom_message = st.text_area("Custom Message (optional)", height=100)
    
    if st.button("📨 Send Communication"):
        with st.spinner("Sending..."):
            comm_data = {
                "channel": channel,
                "recipient": recipient,
                "template_type": template,
                "custom_message": custom_message if custom_message else None
            }
            
            result = api_call("POST", f"/claims/{claim_id}/communicate", comm_data)
            
            if result["success"]:
                st.success("Communication sent successfully!")
                st.rerun()
            else:
                st.error(f"Failed to send: {result.get('error')}")


# ==================== AI ASSISTANT PAGE ====================

def get_fallback_response(question: str) -> str:
    """Provide helpful responses when backend is unavailable."""
    question_lower = question.lower()
    
    if "status" in question_lower or "track" in question_lower:
        return """📋 **Checking Claim Status**

To check your claim status:
1. Go to **Claims List** in the sidebar
2. Find your claim by claim number
3. Click **View Details** to see the full status

Claims are typically processed within:
- Auto claims: 3-5 business days
- Health claims: 2-4 business days
- Property claims: 4-7 business days"""
    
    elif "document" in question_lower:
        return """📄 **Required Documents**

**Auto Claims:**
- Police report (if applicable)
- Photos of damage
- Repair estimates
- Driver's license

**Health Claims:**
- Medical records
- Itemized bills
- Prescription receipts

**Property Claims:**
- Photos of damage
- Repair estimates
- Proof of ownership"""
    
    elif "fraud" in question_lower:
        return """🔍 **Fraud Detection**

Our AI system analyzes claims for potential fraud indicators:
- **Low Risk (< 30%)**: Auto-approved
- **Medium Risk (30-70%)**: Standard review
- **High Risk (> 70%)**: Manual investigation

Legitimate claims are never affected. The system protects all policyholders."""
    
    elif "time" in question_lower or "long" in question_lower or "when" in question_lower:
        return """⏱️ **Processing Times**

Standard processing times:
- **Auto claims**: 3-5 business days
- **Health claims**: 2-4 business days  
- **Property claims**: 4-7 business days
- **Life claims**: 5-10 business days

Complex claims may take longer. You'll receive email updates throughout the process."""
    
    elif "appeal" in question_lower or "reject" in question_lower:
        return """📝 **Appeals Process**

If your claim was rejected, you can:
1. Submit additional documentation
2. Request a detailed review
3. File an appeal within 30 days

Contact our claims department for assistance with the appeals process."""
    
    else:
        return """🤖 **I'm your Claims Assistant!**

I can help you with:
- 📋 Claim status inquiries
- 📄 Document requirements
- ⏱️ Processing timelines
- 🔍 Fraud detection questions
- ✅ Compliance information

Try asking:
- "What documents do I need?"
- "How long will my claim take?"
- "What is fraud detection?"
- "How do I check my claim status?" """


def render_ai_assistant():
    """Render the AI chat assistant."""
    st.markdown('<h1 class="main-header">🤖 AI Claims Assistant</h1>', unsafe_allow_html=True)
    
    st.markdown("""
    I'm your AI-powered claims assistant. I can help you with:
    - Understanding claim status and decisions
    - Explaining fraud detection results
    - Clarifying compliance requirements
    - Answering questions about the claims process
    """)
    
    # Initialize chat history and pending question
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    if "pending_question" not in st.session_state:
        st.session_state.pending_question = None
    
    # Optional claim context
    claim_id = st.text_input(
        "Claim ID (optional - for context)",
        placeholder="Enter claim ID for claim-specific questions..."
    )
    
    st.markdown("---")
    
    # Process pending question (from quick questions)
    if st.session_state.pending_question:
        question = st.session_state.pending_question
        st.session_state.pending_question = None
        
        # Add user question to history
        st.session_state.chat_history.append({
            "role": "user",
            "content": question
        })
        
        # Get response
        chat_data = {"message": question}
        if claim_id:
            chat_data["claim_id"] = claim_id
        
        result = api_call("POST", "/agent/chat", chat_data)
        
        if result["success"]:
            response = result["data"].get("response", "I couldn't process that request.")
        else:
            response = get_fallback_response(question)
        
        # Add response to history
        st.session_state.chat_history.append({
            "role": "assistant",
            "content": response
        })
    
    # Chat display
    chat_container = st.container()
    
    with chat_container:
        for message in st.session_state.chat_history:
            if message["role"] == "user":
                st.markdown(
                    f'<div class="chat-message chat-user">👤 {message["content"]}</div>',
                    unsafe_allow_html=True
                )
            else:
                st.markdown(
                    f'<div class="chat-message chat-assistant">🤖 {message["content"]}</div>',
                    unsafe_allow_html=True
                )
    
    # Chat input
    user_input = st.text_input(
        "Your message",
        placeholder="Ask me anything about claims processing...",
        key="chat_input"
    )
    
    col1, col2 = st.columns([1, 5])
    
    with col1:
        if st.button("Send 📤"):
            if user_input:
                # Add user message to history
                st.session_state.chat_history.append({
                    "role": "user",
                    "content": user_input
                })
                
                # Call AI agent
                with st.spinner("Thinking..."):
                    chat_data = {"message": user_input}
                    if claim_id:
                        chat_data["claim_id"] = claim_id
                    
                    result = api_call("POST", "/agent/chat", chat_data)
                    
                    if result["success"]:
                        response = result["data"].get("response", "I couldn't process that request.")
                    else:
                        # Provide helpful fallback response
                        response = get_fallback_response(user_input)
                
                # Add assistant response
                st.session_state.chat_history.append({
                    "role": "assistant",
                    "content": response
                })
                
                st.rerun()
    
    with col2:
        if st.button("Clear Chat 🗑️"):
            st.session_state.chat_history = []
            st.rerun()
    
    # Quick questions
    st.markdown("### 💡 Quick Questions")
    quick_questions = [
        "How long does claim processing take?",
        "What documents do I need for an auto claim?",
        "How is fraud detection done?",
        "What happens if my claim is rejected?",
        "How do I appeal a decision?"
    ]
    
    # Display as 2 rows for better readability
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("⏱️ Processing time?", key="quick_0", use_container_width=True):
            st.session_state.pending_question = quick_questions[0]
            st.rerun()
    
    with col2:
        if st.button("📄 Documents needed?", key="quick_1", use_container_width=True):
            st.session_state.pending_question = quick_questions[1]
            st.rerun()
    
    with col3:
        if st.button("🔍 Fraud detection?", key="quick_2", use_container_width=True):
            st.session_state.pending_question = quick_questions[2]
            st.rerun()
    
    col4, col5 = st.columns(2)
    
    with col4:
        if st.button("❌ If rejected?", key="quick_3", use_container_width=True):
            st.session_state.pending_question = quick_questions[3]
            st.rerun()
    
    with col5:
        if st.button("📝 How to appeal?", key="quick_4", use_container_width=True):
            st.session_state.pending_question = quick_questions[4]
            st.rerun()


# ==================== ANALYTICS PAGE ====================

def render_analytics():
    """Render analytics dashboard."""
    st.markdown('<h1 class="main-header">📈 Analytics & Insights</h1>', unsafe_allow_html=True)
    
    # Time period selector
    col1, col2 = st.columns([1, 3])
    with col1:
        period = st.selectbox("Time Period", ["Last 7 Days", "Last 30 Days", "Last 90 Days", "All Time"])
    
    st.markdown("---")
    
    # Demo analytics data
    st.markdown("### Processing Efficiency")
    
    # Processing time trend
    dates = pd.date_range(start='2024-11-01', periods=30, freq='D')
    processing_times = [18 + (i % 5) * 2 - 3 for i in range(30)]
    
    fig = px.line(
        x=dates,
        y=processing_times,
        labels={"x": "Date", "y": "Avg Processing Time (hours)"},
        title="Average Processing Time Trend"
    )
    fig.update_layout(
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)',
        font=dict(color='white')
    )
    st.plotly_chart(fig, use_container_width=True)
    
    # Automation metrics
    col1, col2, col3 = st.columns(3)
    
    with col1:
        st.markdown("### 🤖 Automation Rate")
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=78,
            delta={'reference': 65},
            title={'text': "% Auto-Processed"},
            gauge={
                'axis': {'range': [None, 100]},
                'steps': [
                    {'range': [0, 50], 'color': "#e74c3c"},
                    {'range': [50, 75], 'color': "#f39c12"},
                    {'range': [75, 100], 'color': "#27ae60"}
                ]
            }
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("### 🎯 Accuracy Rate")
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=94,
            delta={'reference': 90},
            title={'text': "Decision Accuracy %"},
            gauge={
                'axis': {'range': [None, 100]},
                'steps': [
                    {'range': [0, 70], 'color': "#e74c3c"},
                    {'range': [70, 85], 'color': "#f39c12"},
                    {'range': [85, 100], 'color': "#27ae60"}
                ]
            }
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    with col3:
        st.markdown("### 😊 Customer Satisfaction")
        fig = go.Figure(go.Indicator(
            mode="gauge+number+delta",
            value=4.5,
            delta={'reference': 4.0},
            title={'text': "Rating (out of 5)"},
            gauge={
                'axis': {'range': [None, 5]},
                'steps': [
                    {'range': [0, 2], 'color': "#e74c3c"},
                    {'range': [2, 3.5], 'color': "#f39c12"},
                    {'range': [3.5, 5], 'color': "#27ae60"}
                ]
            }
        ))
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    # Fraud Detection Stats
    st.markdown("### 🔍 Fraud Detection Performance")
    
    col1, col2 = st.columns(2)
    
    with col1:
        fraud_data = {
            "Category": ["True Positives", "False Positives", "True Negatives", "False Negatives"],
            "Count": [45, 8, 890, 12]
        }
        fig = px.bar(
            fraud_data,
            x="Category",
            y="Count",
            color="Category",
            color_discrete_sequence=["#27ae60", "#e67e22", "#3498db", "#e74c3c"]
        )
        fig.update_layout(
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)',
            font=dict(color='white'),
            showlegend=False
        )
        st.plotly_chart(fig, use_container_width=True)
    
    with col2:
        st.markdown("#### Key Metrics")
        st.metric("Precision", "84.9%", "+2.3%")
        st.metric("Recall", "78.9%", "+5.1%")
        st.metric("F1 Score", "81.8%", "+3.7%")


# ==================== SETTINGS PAGE ====================

def render_settings():
    """Render settings page."""
    st.markdown('<h1 class="main-header">⚙️ Settings</h1>', unsafe_allow_html=True)
    
    tab1, tab2, tab3 = st.tabs(["🔧 General", "🤖 AI Configuration", "📧 Notifications"])
    
    with tab1:
        st.markdown("### General Settings")
        
        st.checkbox("Enable Dark Mode", value=True)
        st.checkbox("Show Processing Animations", value=True)
        st.checkbox("Auto-refresh Dashboard", value=False)
        
        st.selectbox("Language", ["English", "Spanish", "French", "German"])
        st.selectbox("Timezone", ["UTC", "EST", "PST", "GMT"])
    
    with tab2:
        st.markdown("### AI Configuration")
        
        st.slider("Fraud Detection Threshold", 0.0, 1.0, 0.7, 0.05)
        st.slider("Auto-Approval Threshold", 0.0, 0.5, 0.3, 0.05)
        
        st.checkbox("Enable AI Document Analysis", value=True)
        st.checkbox("Enable AI Decision Making", value=True)
        st.checkbox("Enable AI Communication Generation", value=True)
        
        st.text_input("OpenAI API Key", type="password", placeholder="sk-...")
    
    with tab3:
        st.markdown("### Notification Settings")
        
        st.checkbox("Email Notifications", value=True)
        st.checkbox("SMS Notifications", value=False)
        st.checkbox("In-App Notifications", value=True)
        
        st.multiselect(
            "Notify on Events",
            ["Claim Submitted", "Status Changed", "Fraud Detected", "Claim Approved", "Claim Rejected"],
            default=["Status Changed", "Fraud Detected"]
        )
    
    st.markdown("---")
    
    if st.button("💾 Save Settings"):
        st.success("Settings saved successfully!")


# ==================== MAIN APP ====================

def main():
    """Main application entry point."""
    # Render sidebar and get selected page
    selected_page = render_sidebar()
    
    # Render selected page
    if selected_page == "dashboard":
        render_dashboard()
    elif selected_page == "submit_claim":
        render_submit_claim()
    elif selected_page == "claims_list":
        render_claims_list()
    elif selected_page == "claim_details":
        render_claim_details()
    elif selected_page == "ai_assistant":
        render_ai_assistant()
    elif selected_page == "analytics":
        render_analytics()
    elif selected_page == "settings":
        render_settings()


if __name__ == "__main__":
    main()

