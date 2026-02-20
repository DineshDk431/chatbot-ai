#!/usr/bin/env python3
"""
Web Matrimonial Chat Launcher
Starts the web server and opens the browser automatically
"""

import os
import sys
import time
import threading
import webbrowser
from pathlib import Path

def main():
    """Launch the web matrimonial chat system"""
    
    print("🌐 WEB MATRIMONIAL CHAT SYSTEM LAUNCHER")
    print("=" * 50)
    
    # Check if web directory exists
    web_dir = Path("web")
    if not web_dir.exists():
        print("❌ Web directory not found!")
        print("💡 Make sure you have the 'web' folder with HTML, CSS, and JS files")
        return False
    
    # Check required files (using premium styles)
    required_files = ["web/index.html", "web/styles_premium.css", "web/script.js"]
    missing_files = []
    
    for file_path in required_files:
        if not Path(file_path).exists():
            missing_files.append(file_path)
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   • {file}")
        return False
    
    print("✅ All web files found")
    
    # Start the web server
    try:
        print("\n🚀 Starting Web Matrimonial Server...")
        print("📡 This will start both HTTP server (port 8080) and WebSocket server (port 8765)")
        print("🌐 Your browser will open automatically")
        print("\n💡 Instructions:")
        print("1. Fill out your matrimonial profile")
        print("2. Start chatting with matches")
        print("3. AI will suggest replies when engagement is low")
        print("4. Use compatibility scores to find better matches")
        print("\n⚠️  Keep this window open while using the chat system")
        print("Press Ctrl+C to stop the server")
        print("-" * 50)
        
        # Import and run the server
        from web_matrimonial_server import main as server_main
        server_main()
        
    except KeyboardInterrupt:
        print("\n\n👋 Web Matrimonial Chat Server stopped!")
        print("Thanks for using our matrimonial platform! 💑")
        return True
    except ImportError as e:
        print(f"❌ Import error: {e}")
        print("💡 Make sure web_matrimonial_server.py exists and all dependencies are installed")
        print("Run: pip install -r requirements.txt")
        return False
    except Exception as e:
        print(f"❌ Server error: {e}")
        return False

if __name__ == "__main__":
    success = main()
    if not success:
        input("\nPress Enter to exit...")
        sys.exit(1)