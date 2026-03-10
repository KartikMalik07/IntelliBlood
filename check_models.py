#!/usr/bin/env python3
"""
Script to check available Gemini models for your API key
Run this to see which models you can use
"""

import os
from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()

print("=" * 60)
print("GEMINI API - AVAILABLE MODELS CHECK")
print("=" * 60)

# Get API key
api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")

if not api_key:
    print("❌ ERROR: No API key found!")
    print("Please set GEMINI_API_KEY or GOOGLE_API_KEY in .env file")
    exit(1)

print(f"✅ API Key found: {api_key[:15]}...\n")

# Configure API
try:
    genai.configure(api_key=api_key)
    print("✅ API configured successfully\n")
except Exception as e:
    print(f"❌ Failed to configure API: {e}")
    exit(1)

# List all available models
print("📋 Available Models:")
print("-" * 60)

try:
    models = genai.list_models()

    generation_models = []
    for model in models:
        # Check if model supports generateContent
        if 'generateContent' in model.supported_generation_methods:
            generation_models.append(model.name)
            print(f"✓ {model.name}")
            print(f"  Display Name: {model.display_name}")
            print(f"  Description: {model.description[:80]}...")
            print(f"  Supported: {', '.join(model.supported_generation_methods)}")
            print()

    if not generation_models:
        print("❌ No models support generateContent!")
    else:
        print("-" * 60)
        print(f"\n🎯 RECOMMENDED MODELS FOR YOUR APP:")
        print("-" * 60)

        # Prioritize models
        preferred_order = ['gemini-pro', 'gemini-1.5-pro', 'gemini-1.5-flash', 'gemini-2.0-flash-exp']

        for preferred in preferred_order:
            for model_name in generation_models:
                if preferred in model_name.lower():
                    print(f"✅ {model_name} (RECOMMENDED)")
                    break

        print("\n💡 UPDATE YOUR main.py TO USE ONE OF THESE MODELS")

except Exception as e:
    print(f"❌ Error listing models: {e}")
    print("\nTrying common models manually...")

    # Try common models manually
    common_models = [
        'models/gemini-pro',
        'models/gemini-1.5-pro',
        'models/gemini-1.5-flash',
        'models/gemini-2.0-flash-exp',
        'gemini-pro',
        'gemini-1.5-pro',
        'gemini-1.5-flash'
    ]

    print("\n🔍 Testing common models:")
    print("-" * 60)

    working_models = []
    for model_name in common_models:
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content("Say 'Hello'")
            if response and response.text:
                print(f"✅ {model_name} - WORKS!")
                working_models.append(model_name)
            else:
                print(f"⚠️  {model_name} - No response")
        except Exception as e:
            error_msg = str(e)
            if "404" in error_msg:
                print(f"❌ {model_name} - Not found")
            elif "quota" in error_msg.lower():
                print(f"⚠️  {model_name} - Quota exceeded")
            else:
                print(f"❌ {model_name} - Error: {error_msg[:50]}")

    if working_models:
        print("\n" + "=" * 60)
        print("🎉 WORKING MODELS FOUND:")
        print("=" * 60)
        for model in working_models:
            print(f"✅ {model}")
        print(f"\n💡 UPDATE main.py line ~33 to use: '{working_models[0]}'")
    else:
        print("\n❌ NO WORKING MODELS FOUND!")
        print("Please check:")
        print("1. Your API key is valid")
        print("2. You have API quota available")
        print("3. Your internet connection")

print("\n" + "=" * 60)
print("CHECK COMPLETE")
print("=" * 60)
