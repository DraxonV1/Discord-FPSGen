import json
import os
import sys
import easygradients as eg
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

def get_snowflake_timestamp(snowflake):
    # Discord Epoch: 2015-01-01T00:00:00.000Z = 1420070400000
    timestamp = (snowflake >> 22) + 1420070400000
    return datetime.fromtimestamp(timestamp / 1000)

def main():
    if sys.platform == "win32":
        os.system("chcp 65001 > nul")
    os.system("cls" if os.name == "nt" else "clear")
    
    print(get_banner())
    print("\n")
    
    if not os.path.exists("fps.json"):
        Logger.error("fps.json not found. Run tool.py first.")
        return
        
    count = 0
    with open("fps.json", "r") as f:
        for line in f:
            line = line.strip()
            if not line: continue
            
            try:
                data = json.loads(line)
                fp = data.get("fingerprint", "")
                
                # Fingerprint format: snowflake.rest_of_string
                parts = fp.split(".")
                if parts:
                    try:
                        snowflake = int(parts[0])
                        creation_date = get_snowflake_timestamp(snowflake)
                        
                        Logger.success(f"FP: {fp[:15]}... | Created: {creation_date.strftime('%Y-%m-%d %H:%M:%S')}")
                        count += 1
                    except ValueError:
                        Logger.error(f"Invalid snowflake in FP: {fp[:15]}...")
                else:
                    Logger.error(f"Invalid FP format: {fp[:15]}...")
                    
            except json.JSONDecodeError:
                Logger.error("Failed to parse JSON line")
                
    Logger.info(f"Checked {count} fingerprints")

if __name__ == "__main__":
    main()
