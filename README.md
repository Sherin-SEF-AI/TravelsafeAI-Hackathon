# TravelSafe AI 🛡️

> **Your AI Guardian for Every Journey**

An AI-powered travel safety platform featuring real-time danger alerts, crowdsourced scam detection, voice emergency hotlines in 10+ languages, and geofence warnings—keeping travelers safe anywhere in the world.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)
![React](https://img.shields.io/badge/react-18.0+-61DAFB.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)

---

## 📋 Table of Contents

- [Overview](#overview)
- [Features](#features)
- [Architecture](#architecture)
- [AI Models & Tools](#ai-models--tools)
- [Tech Stack](#tech-stack)
- [Getting Started](#getting-started)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Author](#author)

---

## Overview

**TravelSafe AI** addresses a critical gap in travel technology: **real-time safety intelligence**. Every year, millions of travelers face preventable dangers—from tourist scams and language barriers to unknowingly entering unsafe areas.

Our platform combines:
- 🤖 **AI-Powered Analysis** – GPT-driven threat assessment and safety recommendations
- 🌍 **Crowdsourced Intelligence** – Community-reported scams with pattern detection
- 📍 **Geospatial Awareness** – Automatic alerts when approaching danger zones
- 🗣️ **Multilingual Support** – Emergency phrases in 10+ languages with voice synthesis

---

## Features

### 🚨 Emergency & Safety
| Feature | Description |
|---------|-------------|
| **SOS Activation** | One-tap emergency alert to all contacts with live location |
| **Voice Emergency Hotline** | Speak "Call police!" in local language with country-specific numbers |
| **Scam Pattern Database** | Crowdsourced reports with AI-powered pattern analysis |
| **Geofence Alerts** | Auto-notification when entering flagged danger zones |

### 🤖 AI Features
| Feature | Description |
|---------|-------------|
| **Safety Chat** | GPT-powered conversational assistant for travel safety advice |
| **Vision Sentinel** | Analyze images for potential safety risks |
| **Guardian AI** | Autonomous real-time threat monitoring with reasoning transparency |
| **Crisis Simulator** | Interactive safety training scenarios |

### 🌍 Travel Tools
| Feature | Description |
|---------|-------------|
| **Travel Dashboard** | Live weather, currency conversion, flight tracking |
| **Visa Checker** | Instant visa requirement lookup by nationality |
| **Embassy Finder** | Locate nearest embassy with contact details |
| **Translation Helper** | Google Translate integration for documents & phrases |

---

## Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                         FRONTEND                                 │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   React 18  │  │  Vite PWA   │  │   Glassmorphism UI      │  │
│  │  TypeScript │  │   Workbox   │  │   Lucide Icons          │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────┬───────────────────────────────────┘
                              │ REST API / WebSocket
┌─────────────────────────────▼───────────────────────────────────┐
│                         BACKEND                                  │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────────────────┐  │
│  │   FastAPI   │  │   Uvicorn   │  │   Pydantic Validation   │  │
│  │   Python    │  │    ASGI     │  │   Async Architecture    │  │
│  └─────────────┘  └─────────────┘  └─────────────────────────┘  │
└─────────────────────────────┬───────────────────────────────────┘
                              │
┌─────────────────────────────▼───────────────────────────────────┐
│                      EXTERNAL SERVICES                           │
│  ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌────────────────────┐  │
│  │ OpenAI   │ │ Google   │ │ Mapbox   │ │ OpenMeteo/Aviation │  │
│  │ GPT-4    │ │Translate │ │ Geocode  │ │ Weather/Flights    │  │
│  └──────────┘ └──────────┘ └──────────┘ └────────────────────┘  │
└─────────────────────────────────────────────────────────────────┘
```

### Data Flow

1. **User Request** → Frontend captures location/input
2. **API Gateway** → FastAPI routes to appropriate service
3. **AI Processing** → OpenAI analyzes threats/generates responses
4. **Real-time Updates** → WebSocket pushes Guardian AI alerts
5. **Response** → Premium UI displays actionable safety information

---

## AI Models & Tools

| Tool | Purpose | Integration |
|------|---------|-------------|
| **OpenAI GPT-3.5/4** | Safety chat, scam analysis, threat assessment | REST API |
| **Google Cloud Translation** | Multilingual emergency phrases | REST API |
| **Web Speech API** | Text-to-speech for voice hotline | Browser Native |
| **Haversine Algorithm** | Geofence distance calculations | Custom Implementation |

### AI Features in Detail

```python
# Scam Pattern Analysis (OpenAI)
response = await openai.chat.completions.create(
    model="gpt-3.5-turbo",
    messages=[
        {"role": "system", "content": "Analyze scam patterns..."},
        {"role": "user", "content": scam_reports}
    ]
)

# Guardian AI Real-time Monitoring
async def analyze_threat(location, context):
    # Correlate multiple data sources
    # Generate reasoning chain
    # Push WebSocket alert
```

---

## Tech Stack

### Frontend
- **React 18** with TypeScript
- **Vite** for development & building
- **React Router v6** for navigation
- **Lucide React** for icons
- **CSS3** with glassmorphism design

### Backend
- **FastAPI** (Python 3.11+)
- **Uvicorn** ASGI server
- **Pydantic** for validation
- **httpx** for async HTTP
- **python-dotenv** for configuration

### APIs & Services
- OpenAI GPT API
- Google Cloud Translation API
- Mapbox Geocoding API
- OpenMeteo Weather API
- ExchangeRate API
- AviationStack API

---

## Getting Started

### Prerequisites

- **Node.js** 18+ and npm
- **Python** 3.11+
- API Keys for: OpenAI, Google Translate, Mapbox, ExchangeRate, AviationStack

### Installation

#### 1. Clone the Repository
```bash
git clone https://github.com/Sherin-SEF-AI/travelsafe-ai.git
cd travelsafe-ai
```

#### 2. Backend Setup
```bash
cd backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Configure environment variables
cp .env.example .env
# Edit .env with your API keys:
# OPENAI_API_KEY=sk-...
# GOOGLE_TRANSLATE_KEY=AIza...
# MAPBOX_API_KEY=pk.ey...
# EXCHANGERATE_API_KEY=...
# AVIATIONSTACK_API_KEY=...

# Start the server
uvicorn main:app --host 0.0.0.0 --port 8000
```

#### 3. Frontend Setup
```bash
cd frontend

# Install dependencies
npm install

# Configure API URL (optional)
echo "VITE_API_URL=http://localhost:8000" > .env

# Start development server
npm run dev -- --host
```

#### 4. Access the Application
- **Frontend**: http://localhost:5173
- **Backend API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

---

## API Endpoints

### Emergency & Safety
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/hotline/countries` | List supported countries |
| GET | `/api/v1/hotline/{code}` | Get emergency numbers & phrases |
| GET | `/api/v1/scams/list` | Get scam reports |
| POST | `/api/v1/scams/report` | Submit scam report |
| GET | `/api/v1/scams/analyze` | AI pattern analysis |
| GET | `/api/v1/geofence/zones` | Get danger zones |
| POST | `/api/v1/geofence/check` | Check location safety |

### AI Features
| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/ai/chat` | Safety chat conversation |
| WS | `/api/v1/guardian/ws` | Guardian AI real-time stream |

### Travel Tools
| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/api/v1/external/weather` | Weather by city |
| GET | `/api/v1/external/currency` | Currency conversion |
| GET | `/api/v1/external/flight` | Flight status |
| POST | `/api/v1/external/translate` | Text translation |

---

## Project Structure

```
travelsafe-ai/
├── backend/
│   ├── app/
│   │   ├── api/v1/           # API endpoints
│   │   │   ├── emergency_hotline.py
│   │   │   ├── scams.py
│   │   │   ├── geofence.py
│   │   │   ├── external.py
│   │   │   └── guardian.py
│   │   ├── core/             # Configuration
│   │   ├── services/         # Business logic
│   │   └── integrations/     # External APIs
│   ├── main.py               # FastAPI app
│   ├── requirements.txt
│   └── .env
├── frontend/
│   ├── src/
│   │   ├── pages/            # Route components
│   │   │   ├── emergency/    # Emergency features
│   │   │   ├── safety/       # Safety features
│   │   │   ├── ai/           # AI features
│   │   │   └── visa/         # Visa tools
│   │   ├── components/       # Reusable UI
│   │   └── App.tsx           # Main router
│   ├── package.json
│   └── vite.config.ts
└── README.md
```

---

## Author

<div align="center">
  <img src="https://gravatar.com/avatar/sherinjosephroy?s=150" alt="Sherin Joseph Roy" style="border-radius: 50%;" />
  
  ### **Sherin Joseph Roy**
  
  **Co-Founder & Head of Products** @ [DeepMost AI](https://deepmost.ai)
  
  *Building enterprise AI systems that connect data, automation, and intelligence to solve real-world challenges.*
  
  [![LinkedIn](https://img.shields.io/badge/LinkedIn-0077B5?style=for-the-badge&logo=linkedin&logoColor=white)](https://www.linkedin.com/in/sherin-roy-deepmost)
  [![GitHub](https://img.shields.io/badge/GitHub-100000?style=for-the-badge&logo=github&logoColor=white)](https://github.com/Sherin-SEF-AI)
  [![Twitter](https://img.shields.io/badge/Twitter-1DA1F2?style=for-the-badge&logo=twitter&logoColor=white)](https://x.com/SherinSEF)
  [![Website](https://img.shields.io/badge/Website-FF7139?style=for-the-badge&logo=Firefox-Browser&logoColor=white)](https://sherinjosephroy.link)
  
  📍 Bangalore, India
</div>

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

<div align="center">
  
  **Built with ❤️ for travelers everywhere**
  
  *TravelSafe AI – Your pocket guardian for safer journeys*
  
</div>
