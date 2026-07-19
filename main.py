import json
import threading
import time
import websocket
import tls_client
import easygradients as eg
import random
import os
import sys
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

# --- CONFIG & STYLING ---
ASCII_ART = """
████▄  ▄▄▄▄   ▄▄▄  ▄▄ ▄▄  ▄▄▄  ▄▄  ▄▄
██  ██ ██▄█▄ ██▀██ ▀█▄█▀ ██▀██ ███▄██
████▀  ██ ██ ██▀██ ██ ██ ▀███▀ ██ ▀██
"""
GRADIENT = ["#00f5a0", "#00d9f5"]
GEN_OUTPUT_FILE = os.path.join("output", "gen", "fps.txt")
CHECKER_INPUT_FILE = os.path.join("input", "fps.txt")
CHECKER_OUTPUT_DIR = os.path.join("output", "checker")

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
    def warning(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[!]', '#ffcc00')} {msg}")

    @staticmethod
    def error(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[×]', '#ff4b2b')} {msg}")

# --- UTILS ---
def press_enter():
    input(f"\n{eg.color('[?]', '#00d9f5')} Press Enter to continue...")

def load_tokens():
    tokens = []
    if os.path.exists("tokens.txt"):
        with open("tokens.txt", "r") as f:
            for line in f:
                line = line.strip()
                if not line: continue
                if ":" in line:
                    tokens.append(line.split(":")[-1])
                else:
                    tokens.append(line)
    return tokens

def load_proxies():
    if os.path.exists("proxies.txt"):
        with open("proxies.txt", "r") as f:
            return [line.strip() for line in f if line.strip()]
    return []

def load_fps():
    fps = []
    if os.path.exists(CHECKER_INPUT_FILE):
        with open(CHECKER_INPUT_FILE, "r") as f:
            for line in f:
                fp = line.strip()
                if fp:
                    fps.append(fp)
    return fps

def get_snowflake_timestamp(snowflake):
    timestamp = (snowflake >> 22) + 1420070400000
    return datetime.fromtimestamp(timestamp / 1000)

def get_age_bucket(created_at):
    seconds = max(0, int((datetime.now() - created_at).total_seconds()))
    units = [
        ("years", 365 * 24 * 60 * 60),
        ("days", 24 * 60 * 60),
        ("hours", 60 * 60),
        ("minutes", 60),
        ("seconds", 1),
    ]

    for name, unit_seconds in units:
        if seconds >= unit_seconds or name == "seconds":
            value = seconds // unit_seconds
            label = name[:-1] if value == 1 else name
            return name, f"{value} {label}"

def prepare_checker_output():
    os.makedirs(CHECKER_OUTPUT_DIR, exist_ok=True)
    for bucket in ("seconds", "minutes", "hours", "days", "years", "invalid"):
        open(os.path.join(CHECKER_OUTPUT_DIR, f"{bucket}.txt"), "w").close()

def write_checker_output(bucket, fp):
    with open(os.path.join(CHECKER_OUTPUT_DIR, f"{bucket}.txt"), "a") as f:
        f.write(fp + "\n")

# --- CORE CLASSES ---

class FPSGenerator:
    def __init__(self, proxies, total_target, threads, concurrency):
        self.proxies = proxies
        self.total_target = total_target
        self.threads = threads
        self.concurrency = concurrency
        self.generated_count = 0
        self.lock = threading.Lock()
        self.running = True

    def get_fingerprint(self):
        while self.running:
            with self.lock:
                if self.generated_count >= self.total_target:
                    self.running = False
                    break
            
            proxy = random.choice(self.proxies) if self.proxies else None
            session = tls_client.Session(client_identifier="chrome_112", random_tls_extension_order=True)
            if proxy:
                p = f"http://{proxy}" if "http" not in proxy else proxy
                session.proxies = {"http": p, "https": p}

            try:
                headers = {
                    'authority': 'discord.com',
                    'accept': '*/*',
                    'content-type': 'application/json',
                    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Safari/537.36',
                }
                response = session.get("https://discord.com/api/v9/experiments", headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    fp = data.get("fingerprint", "")
                    with self.lock:
                        if self.generated_count < self.total_target:
                            os.makedirs(os.path.dirname(GEN_OUTPUT_FILE), exist_ok=True)
                            with open(GEN_OUTPUT_FILE, "a") as f:
                                f.write(fp + "\n")
                            self.generated_count += 1
                            Logger.success(f"[{self.generated_count}/{self.total_target}] Generated: {fp[:30]}...")
            except Exception as e:
                Logger.error(f"Gen Error: {str(e)}")
            time.sleep(0.01)

    def start(self):
        with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            futures = [executor.submit(self.get_fingerprint) for _ in range(self.threads)]
            try:
                for future in futures: future.result()
            except KeyboardInterrupt:
                self.running = False

class Injector:
    def __init__(self, token, fp_data, proxy=None):
        self.token = token
        self.fp_data = fp_data
        self.proxy = proxy
        self.ws = None
        self.heartbeat_interval = 0

    def on_message(self, ws, message):
        data = json.loads(message)
        op, d, t = data.get("op"), data.get("d"), data.get("t")
        if op == 10:
            self.heartbeat_interval = d["heartbeat_interval"] / 1000
            threading.Thread(target=self.heartbeat, daemon=True).start()
            payload = {
                "op": 2,
                "d": {
                    "token": self.token,
                    "capabilities": 16384,
                    "properties": {
                        "os": "Windows", "browser": "Chrome", "device": "",
                        "system_locale": "en-US", "browser_user_agent": "Mozilla/5.0...",
                        "browser_version": "112.0.0.0", "os_version": "10",
                        "release_channel": "stable", "client_build_number": 193906,
                    },
                    "presence": {"status": "online", "since": 0, "activities": [], "afk": False},
                    "compress": False, "client_state": {"guild_versions": {}, "highest_last_message_id": "0"}
                }
            }
            ws.send(json.dumps(payload))
        elif op == 0 and t == "READY":
            Logger.success(f"Connected: {d['user']['username']} | Proxy: {self.proxy if self.proxy else 'None'}")

    def heartbeat(self):
        while True:
            time.sleep(self.heartbeat_interval)
            try: self.ws.send(json.dumps({"op": 1, "d": None}))
            except: break

    def start(self):
        proxy_host, proxy_port, proxy_auth = None, None, None
        if self.proxy:
            clean_proxy = self.proxy.replace("http://", "").replace("https://", "")
            if "@" in clean_proxy:
                auth, host_port = clean_proxy.split("@")
                proxy_auth = auth.split(":")
                proxy_host, proxy_port = host_port.split(":")
            else:
                parts = clean_proxy.split(":")
                proxy_host = parts[0]
                proxy_port = parts[1]

        self.ws = websocket.WebSocketApp(
            "wss://gateway.discord.gg/?v=9&encoding=json",
            on_message=self.on_message,
            on_error=lambda ws, err: Logger.error(f"WS Error: {err}"),
        )
        self.ws.run_forever(
            http_proxy_host=proxy_host,
            http_proxy_port=proxy_port,
            proxy_type="http",
            http_proxy_auth=proxy_auth
        )

# --- MAIN MENU ---

def main():
    if sys.platform == "win32": os.system("chcp 65001 > nul")
    
    while True:
        os.system("cls" if os.name == "nt" else "clear")
        print(get_banner())
        print(f"\n{eg.color('[1]', '#00d9f5')} Generate Fingerprints")
        print(f"{eg.color('[2]', '#00d9f5')} Check/Validate FPS")
        print(f"{eg.color('[3]', '#00d9f5')} Inject FPS")
        print(f"{eg.color('[4]', '#00d9f5')} Exit Tool")
        
        choice = input(f"\n{eg.color('[$]', '#00f5a0')} Choice: ")
        
        if choice == "1":
            proxies = load_proxies()
            if not proxies: Logger.warning("No proxies detected, using direct connection.")
            try:
                target = int(input(f"{eg.color('[$]', '#00d9f5')} Amount: "))
                threads = int(input(f"{eg.color('[$]', '#00d9f5')} Threads: "))
                concurrency = int(input(f"{eg.color('[$]', '#00d9f5')} Concurrency: "))
                gen = FPSGenerator(proxies, target, threads, concurrency)
                gen.start()
            except Exception as e: Logger.error(f"Input Error: {e}")
            press_enter()

        elif choice == "2":
            fps = load_fps()
            if not fps: Logger.error(f"No fingerprints found in {CHECKER_INPUT_FILE}")
            else:
                prepare_checker_output()
                valid = 0
                invalid = 0
                for fp in fps:
                    try:
                        parts = fp.split(".")
                        if len(parts) != 2 or not parts[0] or not parts[1]:
                            Logger.error(f"Invalid FP: {fp[:20]}...")
                            write_checker_output("invalid", fp)
                            invalid += 1
                            continue
                        date = get_snowflake_timestamp(int(parts[0]))
                        if date > datetime.now():
                            Logger.error(f"Invalid FP timestamp in future: {fp[:20]}...")
                            write_checker_output("invalid", fp)
                            invalid += 1
                            continue
                        bucket, age = get_age_bucket(date)
                        write_checker_output(bucket, fp)
                        Logger.success(f"Valid FP: {fp[:20]}... | Created: {date.strftime('%Y-%m-%d %H:%M:%S')} | Age: {age}")
                        valid += 1
                    except:
                        Logger.error(f"Invalid FP: {fp[:20]}...")
                        write_checker_output("invalid", fp)
                        invalid += 1
                Logger.info(f"Checked {len(fps)} fingerprints | Valid: {valid} | Invalid: {invalid}")
                Logger.info(f"Saved checker output in {CHECKER_OUTPUT_DIR}")
            press_enter()

        elif choice == "3":
            tokens = load_tokens()
            fps = load_fps()
            proxies = load_proxies()
            if not tokens or not fps: Logger.error("Missing tokens or fingerprints.")
            else:
                Logger.info(f"Injecting {len(tokens)} tokens...")
                for token in tokens:
                    p = random.choice(proxies) if proxies else None
                    fp = random.choice(fps)
                    threading.Thread(target=lambda: Injector(token, fp, p).start(), daemon=True).start()
                    time.sleep(0.1)
                Logger.info("Injection threads started. Tokens are being hosted.")
            press_enter()

        elif choice == "4":
            sys.exit()

if __name__ == "__main__":
    try: main()
    except KeyboardInterrupt: sys.exit()
