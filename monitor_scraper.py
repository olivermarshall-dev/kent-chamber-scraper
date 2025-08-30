import os
import time
from datetime import datetime

def monitor_scraper_progress():
    """Monitor the scraper's progress by checking files and processes"""
    
    print("=== SCRAPER MONITORING DASHBOARD ===")
    print(f"Start time: {datetime.now().strftime('%H:%M:%S')}")
    
    # Check existing files
    csv_files = [f for f in os.listdir('.') if f.startswith('kent_') and f.endswith('.csv')]
    print(f"\nExisting CSV files: {len(csv_files)}")
    for file in sorted(csv_files):
        stat = os.stat(file)
        size = stat.st_size
        modified = datetime.fromtimestamp(stat.st_mtime).strftime('%H:%M:%S')
        print(f"  {file}: {size} bytes, modified {modified}")
    
    # Check for Chrome processes
    chrome_count = os.popen("ps aux | grep -i chrome | grep -v grep | wc -l").read().strip()
    print(f"\nChrome processes running: {chrome_count}")
    
    # Check for Python processes running scrapers
    python_procs = os.popen("ps aux | grep python3 | grep kent | grep -v grep").read().strip()
    if python_procs:
        print(f"Python scraper processes:")
        for line in python_procs.split('\n'):
            if line.strip():
                parts = line.split()
                pid = parts[1]
                cmd = ' '.join(parts[10:])
                print(f"  PID {pid}: {cmd}")
    else:
        print("No Python scraper processes found")
    
    # Look for temp files that might indicate progress
    temp_files = [f for f in os.listdir('.') if 'temp' in f.lower() and f.endswith('.csv')]
    if temp_files:
        print(f"\nTemporary files found: {temp_files}")
    else:
        print("\nNo temporary progress files yet")
    
    print(f"\nMonitoring complete at {datetime.now().strftime('%H:%M:%S')}")
    print("="*50)

if __name__ == "__main__":
    monitor_scraper_progress()