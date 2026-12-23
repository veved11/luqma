<img src="banner.png" alt="Luqma" width="100%">
 
<div align="center">
 
# 🍽️ Luqma | لقمة
 
**مشروع ضمن برنامج «بناء أنظمة وكلاء الذكاء الاصطناعي» في أكاديمية سدايا**<br>
- **Program Organizer:** @SDAIAAcademy | [أكاديمية سدايا](https://github.com/SDAIAAcademy)
A project for the *Building AI Agent Systems* program
 
## [▶ Live Demo — جرّب لقمة](https://veved11.github.io/luqma/)
 
</div>
 
## عن المشروع
 
لقمة وكيل لتوصيات الأكل بالعربي والإنجليزي. اكتب طلبك، وهو يقارن السعر ورسوم التوصيل والتقييم والعروض، ويرشح لك خيارًا ويوضح السبب، والقرار لك.
 
الـ Live Demo وضع تجريبي مجاني يعمل بقواعد، ووضع الوكيل بالذكاء الاصطناعي (Function Calling) يعمل محليًا بمفتاح OpenAI.
 
> **Sample data only.** Restaurants, prices, ratings and offers are not real, and no delivery platform is integrated.
 
## Try it
 
| Type this | You get |
|---|---|
| `أبي أرخص برجر` | Cheapest burger, plus a better rated one for a little more |
| `باستا ٢٠ ريال` | Pasta within budget |
| `عروض حلا` | Three offers to choose from |
| `وش أصناف الأكل الموجودة` | The full food list |
 
## Features
 
- Arabic / English switch with RTL and LTR layouts
- 19 food types with ready-made questions and three offers each
- Total cost = price after discount × number of meals + delivery fee
- Orders for several people (`برجر لشخصين`): counts the meals needed
- Keeps context for follow-ups (`what about pizza?`)
- Responsive design with dark mode
 
## Two modes
 
| | Demo (Live Demo link) | AI agent (local server) |
|---|---|---|
| Understands text by | Keyword rules, **not AI** | OpenAI function calling |
| Cost | Free | Paid per token |
| API key | Not needed | Stored on the server only |
 
## How the AI mode works
 
```mermaid
flowchart LR
  U[User] --> W[index.html] --> A[FastAPI /api/chat] --> M[OpenAI model]
  M -->|tool call| T[7 tools] --> D[(SQLite)]
  D --> M --> W
```
 
**Tools:** `search_meals`, `search_restaurants`, `compare_prices`, `compare_ratings`, `calculate_total`, `find_offers`, `recommend_alternatives`
 
> The agent loop has been tested with a mock model, not yet with a live OpenAI call.
 
## Run the AI agent locally
 
```bash
pip install -r requirements.txt
cp .env.example .env   # set USE_AI=true and OPENAI_API_KEY
uvicorn app:app
```
 
Open http://127.0.0.1:8000
 
## Project structure
 
| File | What is inside |
|---|---|
| `index.html` | UI and styles, `demoAgent()` (rules), `send()` (server or demo), `questions()` (per food), `setLang()`, embedded sample data |
| `data.json` | Sample meals: food, platform, restaurant, price, delivery, rating, discount, serves |
| `app.py` | SQLite loader, `query()`, the 7 tools, `run_agent()` loop, daily limit, routes |
| `requirements.txt` | Python dependencies |
| `.env.example` | Settings template |
| `.gitignore` | Keeps `.env` out of Git |
| `banner.png` | README banner |
 
`index.html` holds its own copy of `data.json`; update both together.
 
## Cost and safety
 
- Default model `gpt-5.4-nano`: $0.20 input / $1.25 output per 1M tokens (checked Dec 2026).
- Rough estimate, not measured: about $1 per 1,000 messages.
- `DAILY_LIMIT` caps requests per day and resets on restart. Also set a budget in your OpenAI account.
- Never commit `.env`. Add authentication before exposing the server publicly.
 
## Roadmap
 
- Authorised delivery platform APIs in place of sample data
- Evaluation of the AI agent on real Arabic requests
 
