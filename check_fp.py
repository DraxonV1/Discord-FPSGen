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
INPUT_FILE = os.path.join("input", "fps.txt")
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
    def error(msg):
        print(f"{eg.color(f'[{Logger.timestamp()}]', '#909090')} {eg.color('[×]', '#ff4b2b')} {msg}")

def get_snowflake_timestamp(snowflake):
    # Discord Epoch: 2015-01-01T00:00:00.000Z = 1420070400000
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

def prepare_output_files():
    os.makedirs(CHECKER_OUTPUT_DIR, exist_ok=True)
    for bucket in ("seconds", "minutes", "hours", "days", "years", "invalid"):
        open(os.path.join(CHECKER_OUTPUT_DIR, f"{bucket}.txt"), "w").close()

def write_checker_output(bucket, fp):
    with open(os.path.join(CHECKER_OUTPUT_DIR, f"{bucket}.txt"), "a") as f:
        f.write(fp + "\n")

def main():
    if sys.platform == "win32":
        os.system("chcp 65001 > nul")
    os.system("cls" if os.name == "nt" else "clear")
    
    print(get_banner())
    print("\n")
    
    if not os.path.exists(INPUT_FILE):
        Logger.error(f"{INPUT_FILE} not found.")
        return
        
    prepare_output_files()
    total = 0
    valid = 0
    invalid = 0
    with open(INPUT_FILE, "r") as f:
        for line in f:
            fp = line.strip()
            if not fp:
                continue
            total += 1

            try:
                # Fingerprint format: snowflake.rest_of_string
                parts = fp.split(".")
                if len(parts) != 2 or not parts[0] or not parts[1]:
                    Logger.error(f"Invalid FP format: {fp[:15]}...")
                    write_checker_output("invalid", fp)
                    invalid += 1
                    continue

                snowflake = int(parts[0])
                creation_date = get_snowflake_timestamp(snowflake)
                if creation_date > datetime.now():
                    Logger.error(f"Invalid FP timestamp in future: {fp[:15]}...")
                    write_checker_output("invalid", fp)
                    invalid += 1
                    continue

                bucket, age = get_age_bucket(creation_date)
                write_checker_output(bucket, fp)

                Logger.success(
                    f"Valid FP: {fp[:15]}... | Created: {creation_date.strftime('%Y-%m-%d %H:%M:%S')} | Age: {age}"
                )
                valid += 1
            except ValueError:
                Logger.error(f"Invalid snowflake in FP: {fp[:15]}...")
                write_checker_output("invalid", fp)
                invalid += 1
                
    Logger.info(f"Checked {total} fingerprints | Valid: {valid} | Invalid: {invalid}")
    Logger.info(f"Saved checker output in {CHECKER_OUTPUT_DIR}")

if __name__ == "__main__":
    main()
