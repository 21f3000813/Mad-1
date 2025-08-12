#!/usr/bin/env python3
"""
Flask Application Runner with Automatic Port Detection
This script automatically finds an available port and starts the Flask application.
"""

from app import create_app
import socket
import sys

def find_free_port():
    """Find a free port to run the Flask app"""
    ports_to_try = [5000, 5001, 5002, 8000, 8080, 3000, 4000]
    
    for port in ports_to_try:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.bind(('127.0.0.1', port))
                return port
        except OSError:
            print(f"Port {port} is in use, trying next...")
            continue
    
    return None

def check_port_availability(port):
    """Check if a specific port is available"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.bind(('127.0.0.1', port))
            return True
    except OSError:
        return False

if __name__ == '__main__':
    print("🚗 Starting Vehicle Parking App...")
    print("=" * 50)
    
    # Create Flask app
    try:
        app = create_app()
        print("✅ Flask application created successfully")
    except Exception as e:
        print(f"❌ Error creating Flask app: {e}")
        sys.exit(1)
    
    # Find available port
    port = find_free_port()
    
    if port:
        print(f"🌐 Starting server on http://127.0.0.1:{port}")
        print("=" * 50)
        print("📝 Admin Login:")
        print("   Username: admin")
        print("   Password: admin123")
        print("=" * 50)
        print("🛑 Press Ctrl+C to stop the server")
        print()
        
        try:
            app.run(host='127.0.0.1', port=port, debug=True)
        except KeyboardInterrupt:
            print("\n🛑 Server stopped by user")
        except Exception as e:
            print(f"❌ Server error: {e}")
    else:
        print("❌ No free ports available!")
        print("💡 Please close other applications using ports 5000-5002, 8000, 8080, 3000, 4000")
        print("   Or try running: netstat -ano | findstr :5000")
        sys.exit(1)
