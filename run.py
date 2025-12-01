"""
Startup script for AI Claims Processing System

This script helps start both the backend and frontend servers.
"""
import subprocess
import sys
import os
import time
import threading
import webbrowser

def run_backend():
    """Run the FastAPI backend server."""
    print("🚀 Starting Backend Server...")
    subprocess.run([
        sys.executable, "-m", "uvicorn", 
        "backend.main:app", 
        "--reload", 
        "--host", "0.0.0.0",
        "--port", "8000"
    ])

def run_frontend():
    """Run the Streamlit frontend."""
    print("🎨 Starting Frontend Server...")
    subprocess.run([
        sys.executable, "-m", "streamlit", 
        "run", 
        "frontend/app.py",
        "--server.port", "8501"
    ])

def main():
    print("""
    ╔════════════════════════════════════════════════════════════╗
    ║     🛡️ AI-Driven Insurance Claims Processing System 🛡️     ║
    ╠════════════════════════════════════════════════════════════╣
    ║  1. Start Backend Only (FastAPI)                           ║
    ║  2. Start Frontend Only (Streamlit)                        ║
    ║  3. Start Both Servers                                     ║
    ║  4. Exit                                                   ║
    ╚════════════════════════════════════════════════════════════╝
    """)
    
    choice = input("Enter your choice (1-4): ").strip()
    
    if choice == "1":
        run_backend()
    elif choice == "2":
        run_frontend()
    elif choice == "3":
        print("\n⚡ Starting both servers...")
        print("   Backend: http://localhost:8000")
        print("   Frontend: http://localhost:8501")
        print("   API Docs: http://localhost:8000/docs")
        print("\nPress Ctrl+C to stop both servers.\n")
        
        # Start backend in a thread
        backend_thread = threading.Thread(target=run_backend, daemon=True)
        backend_thread.start()
        
        # Wait a moment for backend to start
        time.sleep(2)
        
        # Open browser
        webbrowser.open("http://localhost:8501")
        
        # Run frontend in main thread
        run_frontend()
    elif choice == "4":
        print("Goodbye! 👋")
        sys.exit(0)
    else:
        print("Invalid choice. Please try again.")
        main()

if __name__ == "__main__":
    main()

