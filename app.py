"""Luqma API: OpenAI function calling over a SQLite meal database."""
import datetime, json, os, sqlite3
from pathlib import Path
from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")
USE_AI = os.getenv("USE_AI", "false").lower() == "true"
MODEL = os.getenv("OPENAI_MODEL", "gpt-5.4-nano")
DAILY_LIMIT = int(os.getenv("DAILY_LIMIT", "50"))
used = {}

# Database (swap this layer for a real platform integration)
db = sqlite3.connect(":memory:", check_same_thread=False)
db.row_factory = sqlite3.Row
db.execute("CREATE TABLE meals(food,platform,restaurant,price,delivery,rating,discount,serves)")
db.executemany("INSERT INTO meals VALUES(:food,:platform,:restaurant,:price,:delivery,:rating,:discount,:serves)",
               json.loads((ROOT / "data.json").read_text())["meals"])

def query(food=None, platforms=None, budget=None, people=None, min_rating=None):
    rows = [dict(r) for r in db.execute("SELECT * FROM meals")]
    for r in rows:
        r["qty"] = -(-max(people or 1, 1) // r["serves"])  # meals needed, rounded up
        r["total"] = round(r["price"] * r["qty"] * (1 - r["discount"] / 100) + r["delivery"], 2)
    return sorted((r for r in rows
        if (not food or r["food"] == food) and (not platforms or r["platform"] in platforms)
        and (not budget or r["total"] <= budget) and (not min_rating or r["rating"] >= min_rating)), key=lambda r: r["total"])

def search_meals(**a): return query(**a)
def search_restaurants(**a): return sorted(query(**a), key=lambda r: -r["rating"])
def compare_prices(**a): return query(**a)
def compare_ratings(**a): return search_restaurants(**a)
def calculate_total(**a): return query(**a)
def find_offers(**a): return sorted((r for r in query(**a) if r["discount"]), key=lambda r: -r["discount"])
def recommend_alternatives(max_extra=4, **a):
    rows = query(**a)
    if not rows: return []
    base = rows[0]
    better = [r for r in rows if r["rating"] > base["rating"] and r["total"] - base["total"] <= max_extra]
    return [base] + sorted(better, key=lambda r: -r["rating"])

TOOLS = {
    search_meals: "Find meals matching the filters",
    search_restaurants: "Find restaurants, best rated first",
    compare_prices: "Compare final prices across platforms",
    compare_ratings: "Compare restaurant ratings",
    calculate_total: "Total cost: price after discount plus delivery",
    find_offers: "Find discounted meals",
    recommend_alternatives: "Cheapest option plus better rated ones within max_extra SAR",
}
FILTERS = {
    "food": {"type": "string", "enum": [r[0] for r in db.execute("SELECT DISTINCT food FROM meals")]},
    "platforms": {"type": "array", "items": {"type": "string", "enum": ["HungerStation", "Jahez", "Mrsool"]}},
    "budget": {"type": "number"}, "people": {"type": "integer"}, "min_rating": {"type": "number"},
}
SPECS = [{"type": "function", "function": {"name": f.__name__, "description": d, "parameters": {
    "type": "object", "additionalProperties": False,
    "properties": FILTERS | ({"max_extra": {"type": "number"}} if f is recommend_alternatives else {})}}}
    for f, d in TOOLS.items()]
BY_NAME = {f.__name__: f for f in TOOLS}
SYSTEM = ("You are Luqma, a food ordering agent. Reply in the user's language. "
    "Get every restaurant, price, rating and discount from tools; never invent them. "
    "The data is SAMPLE data, not live, and there is no platform integration: say so. "
    "Ask one short question if the request is too vague. Explain why you recommend an option; the user decides.")

def run_agent(client, messages):
    msgs, items = [{"role": "system", "content": SYSTEM}, *messages], []
    for _ in range(4):
        m = client.chat.completions.create(model=MODEL, messages=msgs, tools=SPECS,
                                           max_completion_tokens=700).choices[0].message
        if not m.tool_calls:
            return {"mode": "ai", "text": m.content or "", "items": items[:4]}
        msgs.append(m.model_dump(exclude_none=True))
        for c in m.tool_calls:
            try:
                out = items = BY_NAME[c.function.name](**json.loads(c.function.arguments or "{}"))
            except (KeyError, TypeError, ValueError):
                out = {"error": "invalid tool call"}
            msgs.append({"role": "tool", "tool_call_id": c.id, "content": json.dumps(out)})
    return {"mode": "ai", "text": "Please rephrase / أعد صياغة طلبك.", "items": []}

class Message(BaseModel):
    role: str = Field(pattern="^(user|assistant)$")
    content: str = Field(max_length=1500)

class Chat(BaseModel):
    messages: list[Message] = Field(min_length=1, max_length=8)

app = FastAPI(title="Luqma")

@app.post("/api/chat")
def chat(body: Chat):
    key, today = os.getenv("OPENAI_API_KEY"), datetime.date.today()
    if not (USE_AI and key) or used.get(today, 0) >= DAILY_LIMIT:
        return {"mode": "demo"}
    used[today] = used.get(today, 0) + 1
    try:
        from openai import OpenAI
        return run_agent(OpenAI(api_key=key, timeout=30, max_retries=0),
                         [m.model_dump() for m in body.messages])
    except Exception as e:
        print("AI error:", type(e).__name__)
        return {"mode": "demo"}

# Only these files are public; .env is never served
@app.get("/")
def home(): return FileResponse(ROOT / "index.html")
