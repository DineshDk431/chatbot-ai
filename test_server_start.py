#!/usr/bin/env python3
"""
Quick test to verify server starts correctly
"""

import sys

print("🧪 Testing Server Startup...")
print("=" * 60)

try:
    print("\n1️⃣ Testing imports...")
    from web_matrimonial_server import WebMatrimonialChatServer
    print("   ✅ Server imports successful")
    
    print("\n2️⃣ Testing server initialization...")
    server = WebMatrimonialChatServer()
    print("   ✅ Server initialized successfully")
    
    print("\n3️⃣ Checking server components...")
    print(f"   • Users loaded: {len(server.users)}")
    print(f"   • AI system: {'✅ Ready' if server.ai_system else '❌ Not loaded'}")
    print(f"   • Database: {'✅ Ready' if hasattr(server, 'db_path') else '❌ Not configured'}")
    
    print("\n✅ Server startup test PASSED!")
    print("\n💡 To start the full server:")
    print("   python start_web_matrimonial.py")
    
except Exception as e:
    print(f"\n❌ Server startup test FAILED!")
    print(f"   Error: {e}")
    print(f"\n💡 Check the error above and fix any issues")
    import traceback
    traceback.print_exc()
    sys.exit(1)
