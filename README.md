# 🏛️ Civix — Smart Complaint Auto-Routing System

An AI-powered Flask web app that routes citizen complaints to the right government department automatically.

## 🏢 Departments
- 💧 Water Supply Department
- ⚡ Electricity Board
- 🛡️ Police Department
- 🏗️ PWD / Roads & Infrastructure
- 🧹 Sanitation & Cleanliness

## 🚀 Setup & Run

### 1. Install dependencies
```bash
pip install -r requirements.txt
```

### 2. Set your Anthropic API Key
```bash
# Linux/Mac
export ANTHROPIC_API_KEY=your_api_key_here

# Windows
set ANTHROPIC_API_KEY=your_api_key_here
```
> Without API key, the app falls back to keyword-based routing automatically.

### 3. Run the app
```bash
python app.py
```

### 4. Open in browser
```
http://localhost:5000
```

## 🧠 How It Works

1. **User submits complaint** — fills form with text + optional photo
2. **AI Analysis** — Claude analyzes both text and image
3. **Smart Routing** — complaint is assigned to the right department with:
   - Priority level (low/medium/high/urgent)
   - Unique ticket ID (CIV-YYYYMMDD-XXXXXX)
   - Action required
   - Estimated resolution time
   - Routing confidence score
4. **Dashboard** — departments can view, filter, and resolve complaints

## 📁 Project Structure
```
civix/
├── app.py              # Flask backend + AI routing logic
├── requirements.txt
├── templates/
│   ├── index.html      # Complaint submission page
│   └── dashboard.html  # Department dashboard
└── static/
    └── uploads/        # Uploaded complaint photos
```

## 🔧 Tech Stack
- **Backend**: Python Flask
- **AI**: Anthropic Claude API (claude-sonnet-4-20250514)
- **Fallback**: Keyword-based routing (no API key needed)
- **Frontend**: Pure HTML/CSS/JS — dark theme with glassmorphism UI
- **Storage**: In-memory (upgrade to SQLite/PostgreSQL for production)
