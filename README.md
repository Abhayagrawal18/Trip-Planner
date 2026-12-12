# ✈️ AI Trip Planner – Agentic AI Travel Booking System

An intelligent, multi-agent AI travel planning system that transforms natural-language travel requests into personalized travel plans. Built using **LangGraph, LangChain, Model Context Protocol (MCP), and Large Language Models (LLMs)**, the application coordinates multiple specialized AI agents to automate travel research and itinerary generation.

Users can simply describe their travel requirements, such as:

> "Plan a 5-day trip from Delhi to Tokyo within my budget."

The system intelligently coordinates different agents to gather travel information, explore accommodation options, analyze weather conditions, and generate a personalized travel itinerary.

---

## 🚀 Key Features

- **Multi-Agent Architecture:** Five specialized AI agents collaborate to generate comprehensive travel plans.
- **Intelligent Orchestration:** LangGraph StateGraph manages agent execution, state transitions, and workflow coordination.
- **MCP Integration:** Connects external services through Model Context Protocol.
- **Flight Information:** Retrieves flight-related information using Aviationstack API.
- **Hotel Research:** Uses Tavily to search for relevant accommodation options.
- **Weather Intelligence:** Integrates OpenWeather API to retrieve destination weather information.
- **Personalized Itineraries:** Generates day-wise travel plans based on user requirements and available information.
- **Persistent Memory:** Maintains conversation context using LangGraph checkpointing.
- **User Authentication:** Secure registration and login using bcrypt password hashing and server-side session tokens.
- **Session Management:** Cookie-based authentication for maintaining user sessions.
- **Interactive UI:** Streamlit-based interface for interacting with the AI travel assistant.

---

## 🏗️ System Architecture

The application follows a multi-agent architecture where LangGraph acts as the central orchestrator.

### Agent Workflow

1. **Flight Agent**
   - Retrieves flight-related information.
   - Uses Aviationstack API through an MCP server.

2. **Hotel Agent**
   - Searches for accommodation options.
   - Uses Tavily for web-based hotel research.

3. **Weather Agent**
   - Retrieves weather information for the destination.
   - Uses OpenWeather API through an MCP server.

4. **Itinerary Agent**
   - Generates personalized day-wise travel itineraries.
   - Considers destination, duration, and user preferences.

5. **Synthesis Agent**
   - Combines outputs from all specialized agents.
   - Produces a structured and comprehensive travel plan.

### Architecture Flow

User Request → LangGraph StateGraph → Specialized AI Agents → MCP Servers / External APIs → Agent Results → Synthesis Agent → Final Travel Plan

---

## 🛠️ Tech Stack

| Category | Technologies |
|---|---|
| Programming Language | Python |
| AI Framework | LangChain |
| Agent Orchestration | LangGraph |
| AI Communication Protocol | Model Context Protocol (MCP) |
| MCP Integration | langchain-mcp-adapters |
| Flight Information | Aviationstack API |
| Weather Information | OpenWeather API |
| Hotel Research | Tavily |
| Frontend | Streamlit |
| Authentication | bcrypt |
| Session Management | Server-side session tokens, Cookies |
| Persistent Memory | LangGraph Checkpointer |
| Database | PostgreSQL |
| Deployment | Render |

---

## 🔄 How It Works

1. The user logs into the application.
2. The user submits a natural-language travel request.
3. LangGraph initializes the workflow and manages the shared state.
4. Specialized agents execute their respective tasks.
5. MCP servers facilitate communication with external services.
6. The collected information is passed to the synthesis agent.
7. The synthesis agent generates a structured travel plan.
8. LangGraph checkpointing maintains conversation context for subsequent interactions.

---

## 🧠 Agentic AI Concepts Implemented

This project demonstrates practical implementation of:

- Multi-Agent Systems
- Agent Orchestration using LangGraph
- StateGraph and Shared State Management
- Model Context Protocol (MCP)
- Tool Calling and External API Integration
- Persistent Conversation Memory
- Authentication and Session Management
- Agent Collaboration and Result Synthesis

---

## 🔐 Authentication & Security

- User registration and login functionality.
- Password hashing using bcrypt.
- Server-side session token management.
- Cookie-based session persistence.
- User-specific conversation threads for maintaining isolated conversational context.

---

## ⚙️ Installation & Setup

### 1. Clone the Repository

```bash
git clone <YOUR_GITHUB_REPOSITORY_URL>
cd AI-Trip-Planner
```

### 2. Create a Virtual Environment

```bash
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

**Linux / macOS:**
```bash
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment Variables

Create a `.env` file in the project root.

```env
GROQ_API_KEY=your_groq_api_key
AVIATIONSTACK_API_KEY=your_aviationstack_api_key
OPENWEATHER_API_KEY=your_openweather_api_key
TAVILY_API_KEY=your_tavily_api_key

DATABASE_URL=your_postgresql_database_url
```

Add any additional configuration required by your application.

### 5. Run the Application

```bash
streamlit run app.py
```

Open the local URL displayed in your terminal.

---

## ☁️ Deployment

The application was deployed using **Render**.

The deployment includes the application environment, external API integrations, authentication functionality, and persistent conversation management.

---

## 🎯 Future Enhancements

- Real-time flight booking integration.
- Hotel reservation functionality.
- Payment gateway integration.
- Advanced budget optimization.
- More intelligent travel recommendations.
- Interactive maps and route visualization.
- Additional specialized agents for transportation and local attractions.

---

## 👨‍💻 Author

**Abhay Agrawal**

- GitHub: https://github.com/Abhayagrawal18

---

⭐ If you find this project interesting, consider giving it a star!
