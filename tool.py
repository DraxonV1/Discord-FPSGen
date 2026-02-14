import sys
import os
import threading
import time
import json
import random
import tls_client
import easygradients as eg
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime

# ASCII Art from BoostToolV2/logger.py
ASCII_ART = """
████▄  ▄▄▄▄   ▄▄▄  ▄▄ ▄▄  ▄▄▄  ▄▄  ▄▄
██  ██ ██▄█▄ ██▀██ ▀█▄█▀ ██▀██ ███▄██
████▀  ██ ██ ██▀██ ██ ██ ▀███▀ ██ ▀██
"""

# Gradient: #00f5a0-00d9f5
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
            session = tls_client.Session(
                client_identifier="chrome_112",
                random_tls_extension_order=True
            )
            
            if proxy:
                if "http" not in proxy:
                    proxy = f"http://{proxy}"
                session.proxies = {"http": proxy, "https": proxy}

            try:
                headers = {
                    'authority': 'discord.com',
                    'accept': '*/*',
                    'accept-language': 'en-US,en;q=0.9',
                    'content-type': 'application/json',
                    'origin': 'https://discord.com',
                    'referer': 'https://discord.com/',
                    'sec-ch-ua': '"Chromium";v="112", "Google Chrome";v="112", "Not:A-Brand";v="99"',
                    'sec-ch-ua-mobile': '?0',
                    'sec-ch-ua-platform': '"Windows"',
                    'sec-fetch-dest': 'empty',
                    'sec-fetch-mode': 'cors',
                    'sec-fetch-site': 'same-origin',
                    'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/112.0.0.0 Safari/537.36',
                }
                
                response = session.get("https://discord.com/api/v9/experiments", headers=headers)
                
                if response.status_code == 200:
                    data = response.json()
                    fingerprint = data.get("fingerprint", "")
                    
                    # Structured JSON Lines format for better readability/parsing
                    output_data = {
                        "fingerprint": fingerprint,
                        "metadata": data
                    }
                    line = json.dumps(output_data)
                    
                    with self.lock:
                        if self.generated_count < self.total_target:
                            with open("fps.json", "a") as f:
                                f.write(line + "\n")
                            self.generated_count += 1
                            Logger.success(f"[{self.generated_count}/{self.total_target}] Generated: {fingerprint[:30]}...")
                else:
                    Logger.error(f"Failed to get fingerprint: {response.status_code}")
                    
            except Exception as e:
                Logger.error(f"Error: {str(e)}")
            
            time.sleep(0.01)

    def start(self):
        # We use a ThreadPoolExecutor with max_workers as 'concurrency' 
        # but the user also asked for 'threads'. 
        # Often these are same, but I'll use concurrency for max_workers 
        # and spawn 'threads' number of worker tasks.
        
        with ThreadPoolExecutor(max_workers=self.concurrency) as executor:
            # We'll submit 'threads' number of workers to the executor
            futures = [executor.submit(self.get_fingerprint) for _ in range(self.threads)]
            
            try:
                for future in futures:
                    future.result()
            except KeyboardInterrupt:
                self.running = False
                Logger.info("Stopping...")
        
        Logger.info(f"Finished. Total generated: {self.generated_count}")

def main():
    if sys.platform == "win32":
        os.system("chcp 65001 > nul")
    
    os.system("cls" if os.name == "nt" else "clear")
    print(get_banner())
    print("\n")

    # Fallback for proxies
    proxies = []
    if os.path.exists("proxies.txt"):
        with open("proxies.txt", "r") as f:
            proxies = [line.strip() for line in f if line.strip()]
    else:
        with open("proxies.txt", "w") as f:
            pass
        Logger.warning("proxies.txt not found. Created empty file.")

    if not proxies:
        Logger.info("No proxies detected. Falling back to no-proxy mode.")
    else:
        Logger.info(f"Loaded {len(proxies)} proxies")

    try:
        fps_to_gen = int(input(f"{eg.color('[$]', '#00d9f5')} FPS to generate: "))
        threads = int(input(f"{eg.color('[$]', '#00d9f5')} Threads: "))
        concurrency = int(input(f"{eg.color('[$]', '#00d9f5')} Concurrency: "))
    except ValueError:
        Logger.error("Invalid input. Please enter numbers.")
        return

    gen = FPSGenerator(proxies, fps_to_gen, threads, concurrency)
    gen.start()

if __name__ == "__main__":
    main()
