
import os
import sys
import json
import requests

# Configuration
OLLAMA_ENDPOINT = "http://localhost:11434/api/chat"
MODEL = "gemma4:31b-cloud"
LOG_FILE = os.path.expanduser("~/kakuriyo-game/session_log.txt")
CAMPAIGN_FILES = [
    os.path.expanduser("~/.hermes-kakuriyo/campaign/kakuriyo_world_chapter.md"),
    os.path.expanduser("~/.hermes-kakuriyo/campaign/kakuriyo_hooks_and_ch1.md")
]

class KakuriyoAIGame:
    def __init__(self):
        self.state = {
            "location": "Ash Gate of Kazumori",
            "hp": 45,
            "inventory": set(),
            "history": [],
            "game_over": False
        }
        self.current_scene = "The drum's third-hour strike still vibrates in your teeth as you step onto the cobblestones of the Ash Gate. The air is thick with charcoal and ozone. Guards look through you, not at you. Deep in the Lower City, a bell tolls."
        self.choices = [
            "Enter the Lower City market",
            "Approach the city guard",
            "Find somewhere quiet to read the message"
        ]
        self.world_context = self._load_world_context()

    def _load_world_context(self):
        context = ""
        for path in CAMPAIGN_FILES:
            try:
                if os.path.exists(path):
                    with open(path, 'r', encoding='utf-8') as f:
                        context += f"\nFILE: {os.path.basename(path)}\n{f.read()}\n"
            except Exception as e:
                context += f"\n[Could not load {path}: {e}]\n"
        return context

    def log_event(self, text):
        try:
            with open(LOG_FILE, "a", encoding="utf-8") as f:
                f.write(text + "\n")
        except:
            pass

    def get_ai_update(self, player_choice):
        prompt = (
            f"Current State: Location={self.state['location']}, HP={self.state['hp']}, Inventory={list(self.state['inventory'])}\n"
            f"Player Choice: {player_choice}\n"
            f"Recent History: {self.state['history'][-3:]}\n"
            "Generate the next scene. Ensure the location updates logically. Do not repeat previous scenes. "
            "Do not award items already in inventory."
        )

        system_msg = (
            "You are the DM of Kakuriyo. Use the brutal poetry voice of the Storyteller skill. "
            "Respond ONLY with valid JSON. No markdown, no preamble.\n"
            "Format: {\"scene\": \"string\", \"choices\": [\"choice1\", \"choice2\", \"choice3\"], \"hp_delta\": number, \"inventory_add\": \"string or null\", \"location\": \"string\"}\n\n"
            f"WORLD CONTEXT:\n{self.world_context}"
        )

        payload = {
            "model": MODEL,
            "messages": [
                {"role": "system", "content": system_msg},
                {"role": "user", "content": prompt}
            ],
            "stream": False,
            "format": "json"
        }

        for attempt in range(2):
            try:
                response = requests.post(OLLAMA_ENDPOINT, json=payload, timeout=30)
                response.raise_for_status()
                message = response.json()['message']['content']
                return json.loads(message)
            except Exception as e:
                if attempt == 0:
                    continue
                return {
                    "scene": "The world blurs for a moment. You find yourself moving forward, though the path is unclear.",
                    "choices": ["Push forward", "Wait", "Search the area"],
                    "hp_delta": 0,
                    "inventory_add": None,
                    "location": self.state["location"]
                }

    def display(self):
        inv_str = ", ".join(self.state["inventory"]) if self.state["inventory"] else "Empty"
        border = "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
        print(f"\n{border}")
        print("KAKURIYO: THE REMNANT'S TRIAL")
        print(f"{border}")
        print(f"Location: {self.state['location']} | HP: {self.state['hp']}/45")
        print(f"Inventory: {inv_str}")
        print(f"{border}\n")
        print(f"{self.current_scene}\n")
        for i, choice in enumerate(self.choices, 1):
            print(f"{i}. {choice}")
        print("q. Quit")

    def run(self):
        self.log_event("--- AI GAME START ---")
        while not self.state["game_over"]:
            self.display()
            user_input = input("\n> ").strip().lower()

            if user_input == 'q':
                print("Exiting Kakuriyo... the cycle continues.")
                break
            
            try:
                choice_idx = int(user_input) - 1
                if 0 <= choice_idx < len(self.choices):
                    choice_text = self.choices[choice_idx]
                    self.log_event(f"Choice: {choice_text}")
                    
                    update = self.get_ai_update(choice_text)
                    
                    self.current_scene = update["scene"]
                    self.state["location"] = update["location"]
                    self.state["hp"] += update.get("hp_delta", 0)
                    
                    item = update.get("inventory_add")
                    if item and item not in self.state["inventory"]:
                        self.state["inventory"].add(item)
                    
                    self.choices = update["choices"]
                    self.state["history"].append(self.current_scene)
                    
                    self.log_event(f"New Locale: {self.state['location']} | HP: {self.state['hp']}")
                    
                    if self.state["hp"] <= 0:
                        self.current_scene = "The world fades to a bruised purple. You have fallen, another forgotten ghost in the ruins of Kakuriyo."
                        self.choices = []
                        self.state["game_over"] = True
                        self.log_event("--- PLAYER DIED ---")
                else:
                    print("Invalid choice.")
            except ValueError:
                print("Please enter a number or 'q'.")

        if self.state["game_over"]:
            self.display()
            print("\nGAME OVER")

if __name__ == "__main__":
    game = KakuriyoAIGame()
    game.run()
