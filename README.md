# 🍃 Twiggy Genie — AI-Powered Food Ordering Assistant

Twiggy Genie is an AI-powered food ordering platform that allows users to discover restaurants, explore menus, manage carts, and place orders through natural-language conversations.

It combines **LLM-powered conversations, MCP (Model Context Protocol), and a Django backend** to make food ordering accessible through AI assistants and a dedicated chat interface.

## 🚀 Key Features

- **Restaurant Discovery:** Search restaurants across six cities based on cuisine, location, ratings, and delivery preferences.
- **Personalized Food Recommendations:** Filter dishes based on dietary preferences such as Vegetarian, Jain, Eggetarian, and Non-Vegetarian.
- **Menu Exploration:** Retrieve restaurant menus and detailed dish information.
- **Smart Cart Management:** Add items, update quantities, and view cart totals.
- **Order Preview:** Generate an order confirmation before placing an order.
- **Order Placement:** Place orders only after explicit user confirmation.
- **Order Tracking:** Track order progress through simulated delivery stages.
- **Order Cancellation:** Cancel eligible orders.
- **MCP Integration:** Expose food-ordering capabilities as tools that external AI assistants can discover and invoke.
- **Conversational AI:** Support multi-turn conversations, clarification, and tool-assisted actions.

## 🏗️ Architecture

```text
                 User / External AI Assistant
                            |
                            v
                     Genie Chat UI
                            |
                            v
                    Django Backend
                            |
               +------------+------------+
               |            |            |
               v            v            v
           AI Agent      REST APIs    MCP Server
               |            |            |
               +------------+------------+
                            |
                            v
                     Business Logic
                            |
                 +----------+----------+
                 |                     |
                 v                     v
             PostgreSQL              Redis
```

### MCP Tool Integration

Twiggy Genie exposes its food-ordering capabilities through a Streamable HTTP MCP server.

Available tools:

| Tool | Description |
|---|---|
| `search_restaurants` | Search restaurants using user preferences |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to the cart |
| `view_cart` | View cart items and totals |
| `preview_order` | Generate an order confirmation |
| `place_order` | Place an order after confirmation |
| `track_order` | Track order status |
| `cancel_order` | Cancel an eligible order |

## 🛠️ Technology Stack

**Backend**
- Python
- Django
- Django REST Framework
- Simple JWT

**AI & Agent**
- LangChain
- LangGraph
- OpenAI
- Model Context Protocol (MCP)

**Database & Infrastructure**
- PostgreSQL
- Redis
- Docker
- Docker Compose
- Gunicorn

**Frontend**
- HTML
- CSS
- JavaScript

## 📁 Project Structure

```text
twiggy-genie/
│
├── backend/
│   ├── accounts/
│   ├── restaurants/
│   ├── commerce/
│   ├── agent/
│   ├── config/
│   ├── mcp_server.py
│   ├── manage.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── index.html
│   ├── style.css
│   └── app.js
│
├── data/
│   └── twiggy_genie_v1/
│
├── evals/
├── docs/
├── docker-compose.yml
├── .env.example
├── .gitignore
└── README.md
```

## ⚙️ Getting Started

### Prerequisites

- Python 3.12
- Docker Desktop
- Docker Compose
- OpenAI API key

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/twiggy-genie.git
cd twiggy-genie
```

### 2. Configure Environment Variables

Create a `.env` file in the project root.

```env
DJANGO_SECRET_KEY=your-django-secret-key
DEBUG=True

POSTGRES_DB=twiggy
POSTGRES_USER=postgres
POSTGRES_PASSWORD=your-password
DB_HOST=db
DB_PORT=5432

OPENAI_API_KEY=your-openai-api-key
```

Use the variable names and additional settings required by your local configuration. Never commit your actual `.env` file or API keys.

### 3. Start the Application

```bash
docker compose up -d --build
```

### 4. Run Database Migrations

```bash
docker compose exec backend python manage.py migrate
```

### 5. Import Restaurant and Dish Dataset

```bash
docker compose exec backend python manage.py import_twiggy_dataset
```

### 6. Collect Static Files

```bash
docker compose exec backend python manage.py collectstatic --noinput
```

### 7. Access the Application

| Service | URL |
|---|---|
| Genie Web Application | http://localhost:8000/ |
| Django Admin | http://localhost:8000/admin/ |
| REST API | http://localhost:8000/api/ |
| MCP Server | http://localhost:8001/mcp |

## 🔐 Order Safety & Validation

Twiggy Genie follows a backend-controlled transaction approach:

- The AI agent interprets user intent and selects appropriate tools.
- The backend validates dietary preferences, allergens, restaurant availability, and budget.
- Order previews generate time-limited confirmation IDs.
- Orders are placed only after explicit user confirmation.
- The backend remains the source of truth for cart contents, pricing, and order state.

**The AI handles language and intent; the backend handles business logic and transaction integrity.**

## 🧪 Evaluation

The project includes an evaluation workflow designed to measure:

- Task completion success rate
- Dietary and allergen constraint violations
- Average tool calls per task
- Response latency
- Token usage and estimated API cost

## 🎯 Project Goal

The goal of Twiggy Genie is to make food ordering interoperable with AI assistants through MCP, while maintaining reliable backend validation and transaction control.

---

**Built with Python, Django, LangGraph, MCP, PostgreSQL, Redis, and Docker.**
