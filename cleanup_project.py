#!/usr/bin/env python3
"""
Project Cleanup Script
Removes unnecessary files and keeps only essential ones
"""

import os
import shutil
from pathlib import Path

# Files and folders to KEEP
KEEP_FILES = {
    # Core system files
    'smart_reply_system.py',
    'web_matrimonial_server.py',
    'start_web_matrimonial.py',
    'web_search.py',
    'dialogue_tracker.py',
    'requirements.txt',
    '.env',
    '.gitignore',
    
    # Web files
    'web/index.html',
    'web/script.js',
    'web/styles_premium.css',
    'web/favicon.ico',
    
    # Documentation
    'ALL_IMPROVEMENTS_COMPLETE.md',
    'FINAL_SYSTEM_STATUS.md',
    'QUICK_START.md',
    'MODEL_LOADING_FIXES.md',
    'SMARTREPLYSYSTEM_INTEGRATION.md',
    
    # Data files
    'topic_examples.csv',
    'intent_examples.csv',
    'emotion_examples.csv',
}

KEEP_FOLDERS = {
    'venv',
    '.git',
    '.vscode',
    '.idea',
    'web',
    'web_matrimonial_data',
    'models',
    '__pycache__',
}

# Files to DELETE
DELETE_FILES = [
    # Old/duplicate files
    'enhanced_web_matrimonial_server.py',
    'improved_simple_chat.py',
    'fix_and_start.py',
    'train_classifier.py',
    'train_reward_model.py',
    'mongodb_rag_system.py',
    'config.py',
    'utils.py',
    
    # Old documentation
    'MATRIMONIAL_CHAT_SETUP.md',
    'SIMPLE_LOGIN_GUIDE.md',
    'TERMINAL_ISSUES_SOLUTION.md',
    'WEB_MATRIMONIAL_GUIDE.md',
    'IMPROVEMENTS_SUMMARY.md',
    
    # Batch files (use Python scripts instead)
    'start_web_matrimonial.bat',
    'start_client.bat',
    'start_server.bat',
    'test_system.bat',
    'fix_memory_issue.bat',
    
    # Test files
    'test_integration.py',
    
    # Cache files
    'chat_cache.pkl',
    'model_cache.pkl',
    
    # Old CSV files
    'conversation_history.csv',
    'feedback.csv',
    'exit_feedback.csv',
    'template_examples.csv',
    'new_intent_examples.csv',
    'new_topic_examples.csv',
    'new_emotion_examples.csv',
    
    # Old web files
    'web/styles.css',  # Using premium version now
    'web/new_intent_examples.csv',
    'web/new_topic_examples.csv',
    'web/new_emotion_examples.csv',
]

DELETE_FOLDERS = [
    'chroma_chat_db',
    'chroma_db',
    'config',
    'conversation_history',
    'improved_chat_data',
    'logs',
    'matrimonial_data',
    'simple_chat_data',
]

def cleanup():
    """Clean up unnecessary files and folders"""
    print("🧹 CLEANING UP PROJECT...")
    print("=" * 60)
    
    deleted_files = 0
    deleted_folders = 0
    
    # Delete files
    print("\n📄 Removing unnecessary files...")
    for file in DELETE_FILES:
        file_path = Path(file)
        if file_path.exists():
            try:
                file_path.unlink()
                print(f"  ✓ Deleted: {file}")
                deleted_files += 1
            except Exception as e:
                print(f"  ✗ Failed to delete {file}: {e}")
    
    # Delete folders
    print("\n📁 Removing unnecessary folders...")
    for folder in DELETE_FOLDERS:
        folder_path = Path(folder)
        if folder_path.exists():
            try:
                shutil.rmtree(folder_path)
                print(f"  ✓ Deleted: {folder}/")
                deleted_folders += 1
            except Exception as e:
                print(f"  ✗ Failed to delete {folder}: {e}")
    
    print("\n" + "=" * 60)
    print(f"✅ Cleanup complete!")
    print(f"   Files deleted: {deleted_files}")
    print(f"   Folders deleted: {deleted_folders}")
    print("\n📦 Your project is now clean and optimized!")
    print("\n🚀 Essential files kept:")
    print("   • smart_reply_system.py (Your trained AI)")
    print("   • web_matrimonial_server.py (Main server)")
    print("   • start_web_matrimonial.py (Launcher)")
    print("   • web/ (Premium UI)")
    print("   • Documentation (All improvements)")
    print("\n💡 To start your system:")
    print("   python start_web_matrimonial.py")

if __name__ == "__main__":
    response = input("⚠️  This will delete unnecessary files. Continue? (yes/no): ")
    if response.lower() in ['yes', 'y']:
        cleanup()
    else:
        print("❌ Cleanup cancelled.")
