from __future__ import annotations
import os, sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Literal
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

DB_PATH = Path(os.getenv("DATABASE_PATH", str(Path(__file__).resolve().parents[1] / "dresssense.db")))
app = FastAPI(title="DressSense AI API", version="1.0.0")
origins = [x.strip() for x in os.getenv("CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173").split(",") if x.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["*"], allow_headers=["*"])

@contextmanager
def db():
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(DB_PATH)
    con.row_factory = sqlite3.Row
    try: yield con
    finally: con.close()

def init_db():
    with db() as con:
        con.execute("""CREATE TABLE IF NOT EXISTS wardrobe(
            id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT NOT NULL, category TEXT NOT NULL,
            color TEXT NOT NULL, season TEXT NOT NULL DEFAULT 'all-season',
            occasion TEXT NOT NULL DEFAULT 'casual', image_url TEXT DEFAULT '',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        con.commit()
init_db()

class WardrobeIn(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    category: Literal["top","bottom","dress","shoes","outerwear","accessory"]
    color: str = Field(min_length=1, max_length=40)
    season: str = "all-season"
    occasion: str = "casual"
    image_url: str = ""

class WardrobePatch(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=80)
    category: Literal["top","bottom","dress","shoes","outerwear","accessory"] | None = None
    color: str | None = None
    season: str | None = None
    occasion: str | None = None
    image_url: str | None = None

class RecommendationIn(BaseModel):
    occasion: str = "casual"
    style: str = "minimal"
    weather: str = "mild"
    preferred_colors: list[str] = []
    wardrobe: list[WardrobeIn] = []

class ColorIn(BaseModel):
    base_color: str
    occasion: str = "everyday"

PALETTES = {
 "black":["white","cream","camel","silver","burgundy"], "white":["navy","denim","olive","black","tan"],
 "blue":["white","beige","grey","brown","cream"], "navy":["white","camel","light blue","burgundy","grey"],
 "red":["black","white","denim","cream","navy"], "green":["cream","brown","black","white","tan"],
 "beige":["white","brown","olive","navy","black"], "pink":["white","grey","navy","cream","denim"],
 "brown":["cream","blue","white","olive","black"], "grey":["black","white","navy","pink","burgundy"]
}
def recommend(data: RecommendationIn):
    items = data.wardrobe
    by = {k: [x for x in items if x.category == k] for k in ("top","bottom","dress","shoes","outerwear","accessory")}
    if by["dress"]:
        main = by["dress"][0]
        pieces = [main.name]
    elif by["top"] and by["bottom"]:
        pieces = [by["top"][0].name, by["bottom"][0].name]
    else:
        pieces = ["A well-fitted top", "neutral trousers or jeans"]
    if by["shoes"]: pieces.append(by["shoes"][0].name)
    else: pieces.append("clean sneakers or occasion-appropriate shoes")
    if data.weather.lower() in ("cold","cool","rainy") and by["outerwear"]: pieces.append(by["outerwear"][0].name)
    elif data.weather.lower() in ("cold","cool","rainy"): pieces.append("a light, weather-appropriate layer")
    if by["accessory"]: pieces.append(by["accessory"][0].name)
    color = (data.preferred_colors[0] if data.preferred_colors else (items[0].color if items else "navy")).lower()
    return {"title": f"{data.style.title()} {data.occasion.title()} Look", "occasion":data.occasion,
      "style":data.style,"weather":data.weather,"pieces":pieces,
      "styling_tip":f"Keep the palette cohesive around {color}; balance proportions and choose accessories that suit the occasion.",
      "disclaimer":"Rule-based styling suggestion, not an AI-generated try-on."}

@app.get("/health")
def health(): return {"status":"ok","service":"dresssense-api","version":"1.0.0"}

@app.get("/api/wardrobe")
def list_wardrobe():
    with db() as con: rows=con.execute("SELECT * FROM wardrobe ORDER BY id DESC").fetchall()
    return [dict(r) for r in rows]

@app.post("/api/wardrobe", status_code=201)
def add_wardrobe(item: WardrobeIn):
    with db() as con:
        cur=con.execute("INSERT INTO wardrobe(name,category,color,season,occasion,image_url) VALUES(?,?,?,?,?,?)",
          (item.name,item.category,item.color,item.season,item.occasion,item.image_url)); con.commit()
        row=con.execute("SELECT * FROM wardrobe WHERE id=?",(cur.lastrowid,)).fetchone()
    return dict(row)

@app.patch("/api/wardrobe/{item_id}")
def update_wardrobe(item_id:int, patch:WardrobePatch):
    values=patch.model_dump(exclude_unset=True)
    if not values: raise HTTPException(400,"No fields supplied")
    with db() as con:
        if not con.execute("SELECT id FROM wardrobe WHERE id=?",(item_id,)).fetchone(): raise HTTPException(404,"Item not found")
        assignments=", ".join(f"{k}=?" for k in values)
        con.execute(f"UPDATE wardrobe SET {assignments} WHERE id=?",(*values.values(),item_id)); con.commit()
        return dict(con.execute("SELECT * FROM wardrobe WHERE id=?",(item_id,)).fetchone())

@app.delete("/api/wardrobe/{item_id}", status_code=204)
def delete_wardrobe(item_id:int):
    with db() as con:
        cur=con.execute("DELETE FROM wardrobe WHERE id=?",(item_id,)); con.commit()
        if not cur.rowcount: raise HTTPException(404,"Item not found")

@app.post("/api/recommendations")
def recommendations(data:RecommendationIn): return recommend(data)

@app.post("/api/color-match")
def color_match(data:ColorIn):
    key=data.base_color.strip().lower()
    matches=PALETTES.get(key,["white","black","navy","beige","grey"])
    return {"base_color":data.base_color,"occasion":data.occasion,"matches":matches,
            "tip":"Use one dominant colour, one supporting neutral, and a small accent."}
