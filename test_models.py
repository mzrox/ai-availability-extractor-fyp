import os
#!/usr/bin/env python3
import warnings
warnings.filterwarnings('ignore', category=FutureWarning)

import google.generativeai as genai

# Configure API
API_KEY = os.getenv("GEMINI_API_KEY", "")
genai.configure(api_key=API_KEY)

print("Testing Gemini API models...")
print("=" * 60)

# List all available models
print("\n[1/2] Listing all available models:")
print("-" * 60)
try:
    available_models = []
    for model in genai.list_models():
        if 'generateContent' in model.supported_generation_methods:
            model_name = model.name.replace('models/', '')
            print(f"  ✅ {model_name}")
            available_models.append(model_name)
    print(f"\nFound {len(available_models)} models with generateContent support")
except Exception as e:
    print(f"  ❌ Error listing models: {e}")
    available_models = []

print("\n" + "=" * 60)
print("\n[2/2] Testing specific models with actual generation:")
print("-" * 60)

# Models to test
test_models = [
    'gemini-2.5-flash',
    'gemini-2.0-flash-exp',
    'gemini-1.5-flash',
    'gemini-1.5-flash-8b',
    'gemini-1.5-pro',
    'gemini-1.0-pro',
    'gemini-pro'
]

working_models = []
test_prompt = "Say 'Hello' in JSON format: {\"message\": \"Hello\"}"

for model_name in test_models:
    try:
        print(f"\n  Testing: {model_name}...", end=" ")
        model = genai.GenerativeModel(model_name)
        response = model.generate_content(test_prompt)
        response_text = response.text[:40].replace('\n', ' ')
        print(f"✅ WORKS")
        print(f"           Response: {response_text}...")
        working_models.append(model_name)
    except Exception as e:
        error_msg = str(e)
        if "404" in error_msg or "not found" in error_msg.lower():
            print(f"❌ NOT FOUND (404)")
        elif "429" in error_msg or "quota" in error_msg.lower() or "rate" in error_msg.lower():
            print(f"⚠️  RATE LIMITED (but model exists)")
            working_models.append(model_name)
        elif "permission" in error_msg.lower() or "denied" in error_msg.lower():
            print(f"⚠️  PERMISSION DENIED (check API key)")
        else:
            print(f"❌ ERROR: {error_msg[:50]}")

print("\n" + "=" * 60)
print(f"\n✅ WORKING MODELS ({len(working_models)}):")
print("-" * 60)
if working_models:
    for model in working_models:
        print(f"  • {model}")
else:
    print("  ⚠️  No working models found!")
    print("\n  Available models from list_models():")
    for model in available_models[:5]:
        print(f"  • {model}")

print("\n" + "=" * 60)
print("\n💡 RECOMMENDED app.py CONFIGURATION:")
print("-" * 60)
if working_models:
    print("GEMINI_MODELS = [")
    for model in working_models:
        print(f"    '{model}',")
    print("]")
else:
    print("# Use models from list_models() above")
    print("GEMINI_MODELS = [")
    for model in available_models[:4]:
        print(f"    '{model}',")
    print("]")

print("\n" + "=" * 60)
