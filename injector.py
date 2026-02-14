import json
import threading
import time
import websocket
import easygradients as eg
import random
import os
import sys
from datetime import datetime

# ASCII Art & Styling (consistent with tool.py)
ASCII_ART = """
████▄  ▄▄▄▄   ▄▄▄  ▄▄ ▄▄  ▄▄▄  ▄▄  ▄▄
██  ██ ██▄█▄ ██▀██ ▀█▄█▀ ██▀██ ███▄██
████▀  ██ ██ ██▀██ ██ ██ ▀███▀ ██ ▀██
"""
GRADIENT = ["#00f5a0", "#00d9f5"]

def get_banner():
    lines = ASCII_ART.strip("\n").split("\n")
    colored_lines = [eg.gradient(line, GRADIENT) for line in lines]
    return "\n".join(colored_lines)

class Logger:
    @staticmethod
    def timestamp():
        return datetime.now().strftime("%H:%M:%S")

    @staticmethod
    def info(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[¡]', '#00d9f5')} {msg}")

    @staticmethod
    def success(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[+]', '#00f5a0')} {msg}")

    @staticmethod
    def error(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[×]', '#ff4b2b')} {msg}")

def load_fingerprints():
    fps = []
    if os.path.exists("fps.json"):
        with open("fps.json", "r") as f:
            for line in f:
                if line.strip():
                    try:
                        fps.append(json.loads(line.strip()))
                    except:
                        pass
    return fps

def load_tokens():
    tokens = []
    if os.path.exists("tokens.txt"):
        with open("tokens.txt", "r") as f:
            for line in f:
                line = line.strip()
                if not line: continue
                
                if ":" in line:
                    parts = line.split(":")
                    possible_token = parts[-1]
                    tokens.append(possible_token)
                else:
                    tokens.append(line)
    return tokens

class Injector:
    def __init__(self, token, fp_data):
        self.token = token
        self.fp_data = fp_data
        self.ws = None
        self.heartbeat_interval = 0
        self.connected = False

    def on_message(self, ws, message):
        data = json.loads(message)
        op = data.get("op")
        d = data.get("d")

        if op == 10:  # Hello
            self.heartbeat_interval = d["heartbeat_interval"] / 1000
            threading.Thread(target=self.heartbeat, daemon=True).start()
            
            payload = {
                "op": 2,
                "d": {
                    "token": self.token,
                    "capabilities": 16381,
                    "properties": {
                        "os": "Windows",
                        "browser": "Chrome",
                        "device": "",
                        "system_locale": "en-US",
                        "browser_user_agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Safari/537.36",
                        "browser_version": "112.0.0.0",
                        "os_version": "10",
                        "referrer": "",
                        "referring_domain": "",
                        "referrer_current": "",
                        "referring_domain_current": "",
                        "release_channel": "stable",
                        "client_build_number": 193906,
                        "client_event_source": None
                    },
                    "presence": {
                        "status": "online",
                        "since": 0,
                        "activities": [],
                        "afk": False
                    },
                    "compress": False,
                    "client_state": {
                        "guild_versions": {},
                        "highest_last_message_id": "0",
                        "read_state_version": 0,
                        "user_guild_settings_version": -1,
                        "user_settings_version": -1,
                        "private_channels_version": "0",
                        "api_code_version": 0
                    }
                }
            }
            
            ws.send(json.dumps(payload))
            Logger.info(f"Sent IDENTIFY for token ending in ...{self.token[-5:]}")

        elif op == 0:  # Dispatch
            t = data.get("t")
            if t == "READY":
                Logger.success(f"Connected: {d['user']['username']}#{d['user']['discriminator']} | FP: {self.fp_data['fingerprint'][:20]}...")
                self.connected = True

    def heartbeat(self):
        while True:
            time.sleep(self.heartbeat_interval)
            try:
                self.ws.send(json.dumps({"op": 1, "d": None}))
            except:
                break

    def on_error(self, ws, error):
        Logger.error(f"WebSocket Error: {error}")

    def on_close(self, ws, close_status_code, close_msg):
        pass

    def start(self):
        self.ws = websocket.WebSocketApp(
            "wss://gateway.discord.gg/?v=9&encoding=json",
            on_message=self.on_message,
            on_error=self.on_error,
            on_close=self.on_close
        )
        self.ws.run_forever()

def worker(token, fps):
    fp = random.choice(fps)
    injector = Injector(token, fp)
    injector.start()

def main():
    if sys.platform == "win32":
        os.system("chcp 65001 > nul")
    os.system("cls" if os.name == "nt" else "clear")
    
    print(get_banner())
    print("\n")
    
    tokens = load_tokens()
    fps = load_fingerprints()
    
    if not tokens:
        Logger.error("No tokens found in tokens.txt")
        return
    if not fps:
        Logger.error("No fingerprints found in fps.json. Run tool.py first.")
        return
        
    Logger.info(f"Loaded {len(tokens)} tokens and {len(fps)} fingerprints")
    
    threads = []
    for token in tokens:
        t = threading.Thread(target=worker, args=(token, fps))
        t.daemon = True
        t.start()
        threads.append(t)
        time.sleep(0.1)
        
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        Logger.info("Stopping...")

if __name__ == "__main__":
    main()
