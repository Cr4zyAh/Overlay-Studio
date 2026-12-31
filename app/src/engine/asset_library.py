"""Overlay Studio - Asset Library: individual placeable models extracted from TaskBar."""
import os, json

# Each asset: id, name, category, svg (inline), width, height, animations (list)
ASSETS = [
 # --- Decorations: Christmas ---
 {"id":"treeA","name":"Pine Tree (Star)","category":"Decorations",
  "svg":'<svg class="pixel" width="28" height="36" viewBox="0 0 14 18"><rect x="6" y="14" width="2" height="4" fill="#5d4037"/><polygon points="7,0 2,6 5,6 1,11 5,11 2,15 12,15 9,11 13,11 9,6 12,6" fill="#1b5e20"/><rect x="6" y="0" width="2" height="2" fill="#ffd700"/><rect x="4" y="5" width="1" height="1" fill="#e53935"/><rect x="8" y="8" width="1" height="1" fill="#ffd700"/></svg>',
  "w":28,"h":36,"anim":[]},
 {"id":"treeB","name":"Small Pine Tree","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="28" viewBox="0 0 11 14"><rect x="5" y="10" width="2" height="4" fill="#5d4037"/><polygon points="5,0 1,5 4,5 0,9 4,9 1,13 10,13 7,9 11,9 7,5 10,5" fill="#1b5e20"/><rect x="5" y="0" width="1" height="1" fill="#fff"/></svg>',
  "w":22,"h":28,"anim":[]},
 {"id":"presentRed","name":"Red Present","category":"Decorations",
  "svg":'<svg class="pixel" width="20" height="20" viewBox="0 0 10 10"><rect x="1" y="2" width="8" height="6" fill="#c62828"/><rect x="4" y="2" width="2" height="6" fill="#ffd700"/><rect x="1" y="4" width="8" height="2" fill="#ffd700"/></svg>',
  "w":20,"h":20,"anim":[]},
 {"id":"presentBlue","name":"Blue Present","category":"Decorations",
  "svg":'<svg class="pixel" width="20" height="20" viewBox="0 0 10 10"><rect x="1" y="2" width="8" height="6" fill="#1976d2"/><rect x="4" y="2" width="2" height="6" fill="#ffd700"/><rect x="1" y="4" width="8" height="2" fill="#ffd700"/></svg>',
  "w":20,"h":20,"anim":[]},
 {"id":"candycane","name":"Candy Cane","category":"Decorations",
  "svg":'<svg class="pixel" width="16" height="26" viewBox="0 0 8 13"><path d="M2,12 L2,4 Q2,1 5,1 Q8,1 8,4 L8,6" fill="none" stroke="#c62828" stroke-width="2"/><rect x="2" y="4" width="2" height="2" fill="#fff"/></svg>',
  "w":16,"h":26,"anim":[]},
 {"id":"snowman","name":"Snowman","category":"Decorations",
  "svg":'<svg class="pixel" width="24" height="30" viewBox="0 0 12 15"><ellipse cx="6" cy="11" rx="4" ry="3" fill="#fff"/><ellipse cx="6" cy="6" rx="3" ry="3" fill="#fff"/><rect x="3" y="1" width="6" height="2" fill="#212121"/><rect x="5" y="5" width="1" height="1" fill="#212121"/><rect x="7" y="5" width="1" height="1" fill="#212121"/><rect x="5" y="7" width="2" height="1" fill="#e57373"/></svg>',
  "w":24,"h":30,"anim":[]},
 # --- Decorations: Halloween ---
 {"id":"pumpkin","name":"Pumpkin","category":"Decorations",
  "svg":'<svg class="pixel" width="26" height="24" viewBox="0 0 13 12"><rect x="2" y="3" width="9" height="8" fill="#e65100"/><rect x="3" y="5" width="2" height="2" fill="#212121"/><rect x="8" y="5" width="2" height="2" fill="#212121"/><rect x="5" y="8" width="3" height="2" fill="#212121"/><rect x="6" y="0" width="1" height="2" fill="#388e3c"/></svg>',
  "w":26,"h":24,"anim":[]},
 {"id":"tombstone","name":"Tombstone","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="28" viewBox="0 0 11 14"><path d="M2,14 V5 A4,4 0 0,1 9,5 V14 Z" fill="#757575"/><rect x="4" y="7" width="3" height="1" fill="#212121"/></svg>',
  "w":22,"h":28,"anim":[]},
 {"id":"deadTree","name":"Dead Tree","category":"Decorations",
  "svg":'<svg class="pixel" width="36" height="48" viewBox="0 0 18 24"><rect x="8" y="0" width="2" height="24" fill="#5d4037"/><rect x="2" y="6" width="6" height="2" fill="#5d4037"/><rect x="10" y="4" width="6" height="2" fill="#5d4037"/><rect x="0" y="8" width="4" height="2" fill="#5d4037"/></svg>',
  "w":36,"h":48,"anim":[]},
 # --- Decorations: Spring ---
 {"id":"flowerPink","name":"Pink Flower","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="26" viewBox="0 0 11 13"><rect x="4" y="7" width="3" height="6" fill="#7cb342"/><rect x="3" y="2" width="5" height="5" fill="#f48fb1"/><rect x="2" y="3" width="7" height="3" fill="#f48fb1"/><rect x="4" y="3" width="3" height="2" fill="#ffeb3b"/></svg>',
  "w":22,"h":26,"anim":[]},
 {"id":"flowerYellow","name":"Yellow Flower","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="26" viewBox="0 0 11 13"><rect x="4" y="7" width="3" height="6" fill="#7cb342"/><rect x="3" y="2" width="5" height="5" fill="#ffeb3b"/><rect x="2" y="3" width="7" height="3" fill="#ffeb3b"/><rect x="4" y="3" width="3" height="2" fill="#e53935"/></svg>',
  "w":22,"h":26,"anim":[]},
 {"id":"mushroom","name":"Mushroom","category":"Decorations",
  "svg":'<svg class="pixel" width="24" height="24" viewBox="0 0 12 12"><rect x="4" y="7" width="4" height="5" fill="#fff9c4"/><ellipse cx="6" cy="5" rx="5" ry="4" fill="#e53935"/><rect x="5" y="4" width="1" height="1" fill="#fff"/><rect x="7" y="4" width="1" height="1" fill="#fff"/></svg>',
  "w":24,"h":24,"anim":[]},
 {"id":"sprout","name":"Sprout","category":"Decorations",
  "svg":'<svg class="pixel" width="20" height="22" viewBox="0 0 10 11"><rect x="4" y="7" width="2" height="4" fill="#7cb342"/><rect x="2" y="3" width="6" height="4" fill="#7cb342"/><rect x="3" y="4" width="4" height="2" fill="#a5d6a7"/></svg>',
  "w":20,"h":22,"anim":[]},
 # --- Decorations: NewYear ---
 {"id":"balloonGold","name":"Gold Balloon","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="34" viewBox="0 0 11 17"><ellipse cx="5" cy="7" rx="4" ry="5" fill="#ffd700"/><rect x="4" y="12" width="3" height="5" fill="#8d6e63"/></svg>',
  "w":22,"h":34,"anim":[]},
 {"id":"balloonRed","name":"Red Balloon","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="34" viewBox="0 0 11 17"><ellipse cx="5" cy="7" rx="4" ry="5" fill="#e53935"/><rect x="4" y="12" width="3" height="5" fill="#8d6e63"/></svg>',
  "w":22,"h":34,"anim":[]},
 {"id":"balloonBlue","name":"Blue Balloon","category":"Decorations",
  "svg":'<svg class="pixel" width="22" height="34" viewBox="0 0 11 17"><ellipse cx="5" cy="7" rx="4" ry="5" fill="#1976d2"/><rect x="4" y="12" width="3" height="5" fill="#8d6e63"/></svg>',
  "w":22,"h":34,"anim":[]},
 {"id":"trophy","name":"Trophy","category":"Decorations",
  "svg":'<svg class="pixel" width="26" height="32" viewBox="0 0 13 16"><rect x="4" y="0" width="5" height="7" fill="#ffd700"/><rect x="3" y="7" width="7" height="3" fill="#ffd700"/><rect x="4" y="9" width="5" height="6" fill="#ffd700"/><rect x="5" y="15" width="3" height="1" fill="#8d6e63"/></svg>',
  "w":26,"h":32,"anim":[]},
 # --- Decorations: Minecraft ---
 {"id":"oakTree","name":"Oak Tree","category":"Decorations",
  "svg":'<svg class="pixel" width="36" height="52" viewBox="0 0 18 26"><rect x="7" y="16" width="4" height="10" fill="#5c4028"/><rect x="3" y="6" width="12" height="11" fill="#3c5d1e"/><rect x="2" y="8" width="14" height="7" fill="#5c8e32"/><rect x="5" y="2" width="8" height="6" fill="#4d7a27"/></svg>',
  "w":36,"h":52,"anim":[]},
 {"id":"craftingTable","name":"Crafting Table","category":"Decorations",
  "svg":'<svg class="pixel" width="24" height="24" viewBox="0 0 12 12"><rect x="0" y="0" width="12" height="12" fill="#a07148"/><rect x="1" y="1" width="10" height="2" fill="#5c4028"/><rect x="2" y="4" width="8" height="6" fill="#866043"/></svg>',
  "w":24,"h":24,"anim":[]},
 {"id":"furnace","name":"Furnace","category":"Decorations",
  "svg":'<svg class="pixel" width="24" height="24" viewBox="0 0 12 12"><rect x="0" y="0" width="12" height="12" fill="#737373"/><rect x="2" y="2" width="8" height="8" fill="#404040"/><rect x="4" y="6" width="4" height="4" fill="#212121"/><rect x="5" y="7" width="2" height="2" fill="#e65100"/></svg>',
  "w":24,"h":24,"anim":[]},
 # --- Characters ---
 {"id":"santa","name":"Santa Claus","category":"Characters",
  "svg":'<svg class="pixel" width="40" height="44" viewBox="0 0 16 18"><rect x="0" y="8" width="4" height="6" fill="#1b5e20"/><rect x="5" y="1" width="6" height="2" fill="#c62828"/><rect x="4" y="3" width="7" height="2" fill="#c62828"/><rect x="3" y="5" width="9" height="1" fill="#fff"/><rect x="5" y="6" width="6" height="3" fill="#ffcc80"/><rect x="8" y="7" width="1" height="1" fill="#000"/><rect x="4" y="9" width="8" height="3" fill="#fff"/><rect x="4" y="10" width="7" height="4" fill="#c62828"/></svg>',
  "w":40,"h":44,"anim":["walk"]},
 {"id":"steve","name":"Steve","category":"Characters",
  "svg":'<svg class="pixel" width="26" height="38" viewBox="0 0 12 18"><rect x="3" y="1" width="6" height="2" fill="#2d1b00"/><rect x="3" y="3" width="6" height="4" fill="#cbb291"/><rect x="4" y="4" width="1" height="1" fill="#2b43a9"/><rect x="7" y="4" width="1" height="1" fill="#2b43a9"/><rect x="4" y="7" width="4" height="5" fill="#00a8a8"/><rect x="4" y="12" width="2" height="4" fill="#2c3b8e"/><rect x="7" y="12" width="2" height="4" fill="#2c3b8e"/></svg>',
  "w":26,"h":38,"anim":["walk"]},
 {"id":"ghost","name":"Ghost","category":"Characters",
  "svg":'<svg class="pixel" width="34" height="34" viewBox="0 0 16 16"><path d="M4,2 L12,2 L14,6 L14,14 L12,12 L10,14 L8,12 L6,14 L4,12 L2,14 L2,6 Z" fill="#e0f7fa"/><rect x="5" y="5" width="2" height="2" fill="#1a237e"/><rect x="9" y="5" width="2" height="2" fill="#1a237e"/></svg>',
  "w":34,"h":34,"anim":["drift"]},
 {"id":"bunny","name":"Bunny","category":"Characters",
  "svg":'<svg class="pixel" width="40" height="44" viewBox="0 0 16 18"><rect x="5" y="0" width="2" height="4" fill="#fff"/><rect x="9" y="0" width="2" height="4" fill="#fff"/><rect x="4" y="4" width="8" height="6" fill="#fff"/><rect x="6" y="6" width="1" height="1" fill="#212121"/><rect x="9" y="6" width="1" height="1" fill="#212121"/><rect x="4" y="10" width="8" height="5" fill="#fff"/></svg>',
  "w":40,"h":44,"anim":["hop","walk"]},
 {"id":"pig","name":"Pig","category":"Characters",
  "svg":'<svg class="pixel" width="24" height="20" viewBox="0 0 12 10"><rect x="2" y="3" width="8" height="6" fill="#f8bbd0"/><rect x="3" y="4" width="1" height="1" fill="#212121"/><rect x="8" y="4" width="1" height="1" fill="#212121"/><rect x="4" y="6" width="4" height="2" fill="#f48fb1"/></svg>',
  "w":24,"h":20,"anim":["wander"]},
 {"id":"creeper","name":"Creeper","category":"Characters",
  "svg":'<svg class="pixel" width="24" height="30" viewBox="0 0 12 15"><rect x="2" y="0" width="8" height="8" fill="#5c8e32"/><rect x="4" y="3" width="1" height="1" fill="#000"/><rect x="7" y="3" width="1" height="1" fill="#000"/><rect x="5" y="5" width="2" height="2" fill="#000"/><rect x="2" y="8" width="8" height="7" fill="#5c8e32"/></svg>',
  "w":24,"h":30,"anim":["wander"]},
 {"id":"butterfly","name":"Butterfly","category":"Characters",
  "svg":'<svg class="pixel" width="16" height="16" viewBox="0 0 8 8"><rect x="1" y="2" width="2" height="4" fill="#f48fb1"/><rect x="5" y="2" width="2" height="4" fill="#f48fb1"/><rect x="3" y="3" width="2" height="2" fill="#212121"/></svg>',
  "w":16,"h":16,"anim":["fly"]},
 # --- Floors ---
 {"id":"snowGround","name":"Snow Ground","category":"Floors",
  "svg":'<svg width="240" height="20" viewBox="0 0 240 20"><rect width="240" height="12" fill="#e8f4f8"/><rect y="12" width="240" height="8" fill="#d4e8ef"/><rect y="12" width="240" height="2" fill="#b0d4e3"/></svg>',
  "w":240,"h":20,"anim":[]},
 {"id":"grassGround","name":"Grass Ground","category":"Floors",
  "svg":'<svg width="240" height="20" viewBox="0 0 240 20"><rect width="240" height="12" fill="#5c8e32"/><rect y="12" width="240" height="8" fill="#866043"/></svg>',
  "w":240,"h":20,"anim":[]},
 {"id":"dirtGround","name":"Dirt Ground","category":"Floors",
  "svg":'<svg width="240" height="16" viewBox="0 0 240 16"><rect width="240" height="10" fill="#261c14"/><rect y="10" width="240" height="6" fill="#3d2817"/></svg>',
  "w":240,"h":16,"anim":[]},
 {"id":"nightGround","name":"Night Ground","category":"Floors",
  "svg":'<svg width="240" height="16" viewBox="0 0 240 16"><rect width="240" height="10" fill="#1a1a2e"/><rect y="10" width="240" height="6" fill="#16213e"/></svg>',
  "w":240,"h":16,"anim":[]},
]

def categories():
    return sorted(set(a["category"] for a in ASSETS))

def by_category(cat):
    return [a for a in ASSETS if a["category"] == cat]

def get(asset_id):
    for a in ASSETS:
        if a["id"] == asset_id:
            return a
    return None
