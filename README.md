# 🛡️ AI-Driven Insurance Claims Processing System

An end-to-end autonomous claims processing and settlement system powered by AI. This solution leverages intelligent automation, document/image analysis, and smart decision engines to streamline the claims lifecycle - from First Notice of Loss (FNOL) to final settlement.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.29+-red.svg)
![LangChain](https://img.shields.io/badge/LangChain-0.1+-orange.svg)

## 🌟 Key Features

### 1. End-to-End Claims Automation
- **FNOL Processing**: Automated First Notice of Loss intake and registration
- **Workflow Orchestration**: LangGraph-powered workflow for complete claim lifecycle
- **Auto-Decision Engine**: AI-driven approval/rejection/escalation decisions
- **Settlement Processing**: Automated calculation and payment initiation

### 2. AI-Powered Document & Image Analysis
- **Multi-format Support**: PDF, DOCX, Images (PNG, JPG, JPEG)
- **OCR Integration**: Text extraction from images using Tesseract
- **Intelligent Classification**: Automatic document type identification
- **Key Information Extraction**: Dates, amounts, parties, medical details
- **Validation**: Cross-reference document content with claim details

### 3. Fraud Detection Engine
- **Rule-Based Detection**: Pre-configured fraud patterns and indicators
- **AI Analysis**: LLM-powered sophisticated fraud pattern recognition
- **Risk Scoring**: 0-100% fraud probability score
- **Indicator Breakdown**: Detailed explanation of each risk factor
- **Real-time Alerts**: Automatic flagging of high-risk claims

### 4. Regulatory Compliance Checker
- **Multi-Regulation Support**: HIPAA, GDPR, SOX, State Insurance Laws
- **Automated Validation**: Real-time compliance checking
- **Violation Detection**: Identify and categorize compliance issues
- **Remediation Guidance**: Actionable steps to resolve violations
- **Timeline Monitoring**: Processing deadline compliance tracking

### 5. Customer Communication Automation
- **Template Library**: Pre-built templates for all claim stages
- **AI Personalization**: LLM-enhanced message customization
- **Multi-Channel**: Email, SMS, In-app notifications
- **Status Updates**: Automated progress notifications
- **Custom Messaging**: Generate tailored communications

### 6. Audit Trail & Explainability
- **Complete History**: Every action logged with timestamp
- **AI Explanations**: Human-readable explanations for AI decisions
- **Compliance Reports**: Detailed audit reports for regulators
- **Timeline View**: Visual representation of claim journey
- **Decision Transparency**: Full breakdown of decision factors

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                     Streamlit Frontend                          │
│  ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐ ┌─────────┐  │
│  │Dashboard│ │ Claims  │ │   AI    │ │Analytics│ │Settings │  │
│  │         │ │  List   │ │Assistant│ │         │ │         │  │
│  └─────────┘ └─────────┘ └─────────┘ └─────────┘ └─────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      FastAPI Backend                            │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                    REST API Layer                        │  │
│  │   /claims  /documents  /fraud  /compliance  /agent       │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   Service Layer                          │  │
│  │ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐ ┌────────┐  │  │
│  │ │Document│ │ Fraud  │ │Complian│ │  Audit │ │ Comms  │  │  │
│  │ │Service │ │Service │ │Service │ │Service │ │Service │  │  │
│  │ └────────┘ └────────┘ └────────┘ └────────┘ └────────┘  │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │              LangChain/LangGraph Agents                  │  │
│  │ ┌─────────────────────┐  ┌─────────────────────┐        │  │
│  │ │   Claims Workflow   │  │    Claims Agent     │        │  │
│  │ │   (LangGraph)       │  │    (LangChain)      │        │  │
│  │ └─────────────────────┘  └─────────────────────┘        │  │
│  └──────────────────────────────────────────────────────────┘  │
│                              │                                  │
│  ┌──────────────────────────────────────────────────────────┐  │
│  │                   Database Layer                         │  │
│  │              SQLite / PostgreSQL                         │  │
│  └──────────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────┐
│                      External Services                          │
│  ┌────────┐  ┌────────┐  ┌────────┐  ┌────────┐               │
│  │ OpenAI │  │  SMTP  │  │Tesseract│ │  SMS   │               │
│  │  API   │  │ Server │  │  OCR   │  │Provider│               │
│  └────────┘  └────────┘  └────────┘  └────────┘               │
└─────────────────────────────────────────────────────────────────┘
```

## 📁 Project Structure

```
Insurance_hackethon/
├── backend/
│   ├── __init__.py
│   ├── main.py              # FastAPI application
│   ├── config.py            # Configuration settings
│   ├── agents/
│   │   ├── __init__.py
│   │   ├── claims_workflow.py   # LangGraph workflow
│   │   └── claims_agent.py      # LangChain agent
│   ├── database/
│   │   ├── __init__.py
│   │   └── db.py            # SQLAlchemy models
│   ├── models/
│   │   ├── __init__.py
│   │   └── schemas.py       # Pydantic schemas
│   └── services/
│       ├── __init__.py
│       ├── document_service.py
│       ├── fraud_service.py
│       ├── compliance_service.py
│       ├── audit_service.py
│       └── communication_service.py
├── frontend/
│   ├── __init__.py
│   └── app.py               # Streamlit application
├── uploads/                 # Document storage
├── .env.example            # Environment template
├── requirements.txt        # Dependencies
├── run.py                  # Startup script
└── README.md
```

## 🚀 Getting Started

### Prerequisites

- Python 3.10 or higher
- pip (Python package manager)
- OpenAI API key (for AI features)
- Tesseract OCR (optional, for image text extraction)

### Installation

1. **Clone or navigate to the project directory:**
   ```bash
   cd Insurance_hackethon
   ```

2. **Create and activate a virtual environment:**
   ```bash
   # Windows
   python -m venv venv
   venv\Scripts\activate

   # Linux/Mac
   python -m venv venv
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Set up environment variables:**
   ```bash
   # Copy the example file
   cp .env.example .env

   # Edit .env and add your OpenAI API key
   # OPENAI_API_KEY=sk-your-key-here
   ```

5. **Install Tesseract OCR (optional, for image processing):**
   - **Windows**: Download from [UB-Mannheim](https://github.com/UB-Mannheim/tesseract/wiki)
   - **Linux**: `sudo apt-get install tesseract-ocr`
   - **Mac**: `brew install tesseract`

### Running the Application

**Option 1: Using the startup script**
```bash
python run.py
```
Then choose:
- `1` for Backend only
- `2` for Frontend only
- `3` for Both servers

**Option 2: Manual startup**

Start the backend (Terminal 1):
```bash
uvicorn backend.main:app --reload --port 8000
```

Start the frontend (Terminal 2):
```bash
streamlit run frontend/app.py --server.port 8501
```

### Access Points

- **Frontend Dashboard**: http://localhost:8501
- **Backend API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs
- **Alternative API Docs**: http://localhost:8000/redoc

## 📚 API Documentation

### Claims Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/claims` | Create a new claim |
| GET | `/api/claims` | List all claims |
| GET | `/api/claims/{id}` | Get claim details |
| PUT | `/api/claims/{id}` | Update claim |
| POST | `/api/claims/{id}/process` | Start processing workflow |

### Document Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/claims/{id}/documents` | Upload document |
| GET | `/api/claims/{id}/documents` | List claim documents |
| POST | `/api/claims/{id}/documents/{doc_id}/analyze` | Analyze document |

### Analysis Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/claims/{id}/fraud-check` | Run fraud analysis |
| POST | `/api/claims/{id}/compliance-check` | Run compliance check |
| GET | `/api/claims/{id}/audit-trail` | Get audit trail |
| GET | `/api/claims/{id}/audit-report` | Generate audit report |

### AI Agent Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/agent/chat` | Chat with AI assistant |
| POST | `/api/claims/{id}/explain-decision` | Get decision explanation |

### Dashboard Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/dashboard/stats` | Get dashboard statistics |
| GET | `/api/dashboard/claims-by-status` | Claims count by status |
| GET | `/api/dashboard/claims-by-type` | Claims count by type |

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key for AI features | Required |
| `DATABASE_URL` | Database connection string | SQLite |
| `DEBUG` | Enable debug mode | True |
| `SECRET_KEY` | JWT secret key | Change in production |
| `FRAUD_RISK_THRESHOLD` | Fraud detection threshold | 0.7 |
| `AUTO_APPROVE_THRESHOLD` | Auto-approval threshold | 0.3 |

### Fraud Detection Thresholds

- **< 0.3**: Low risk - Auto-approve eligible
- **0.3 - 0.7**: Medium risk - Standard review
- **> 0.7**: High risk - Manual investigation required

## 🔒 Security Features

- JWT-based authentication (extendable)
- Input validation with Pydantic
- SQL injection protection via SQLAlchemy ORM
- CORS configuration
- Sensitive data encryption
- Audit logging for all actions

## 📊 Monitoring & Logging

- Built-in health check endpoint
- Loguru for structured logging
- Complete audit trail for compliance
- Performance metrics tracking

## 🧪 Testing

```bash
# Run tests (when implemented)
pytest tests/

# Run with coverage
pytest --cov=backend tests/
```

## 🛠️ Development

### Adding New Features

1. **New Service**: Add to `backend/services/`
2. **New Endpoint**: Add to `backend/main.py`
3. **New Schema**: Add to `backend/models/schemas.py`
4. **New Page**: Add to `frontend/app.py`

### Code Style

- Follow PEP 8 guidelines
- Use type hints
- Add docstrings to all functions
- Keep functions focused and small

## 📈 Future Enhancements

- [ ] User authentication system
- [ ] Role-based access control
- [ ] Advanced ML fraud detection models
- [ ] Integration with payment gateways
- [ ] Mobile application
- [ ] Real-time notifications via WebSocket
- [ ] Multi-language support
- [ ] Advanced analytics dashboard
- [ ] Batch claim processing
- [ ] API rate limiting

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Commit your changes
4. Push to the branch
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 👥 Team

Built for Insurance Hackathon 2024

## 📞 Support

For questions or support, please open an issue in the repository.

---

**Made with ❤️ using FastAPI, Streamlit, LangChain, and LangGraph**

