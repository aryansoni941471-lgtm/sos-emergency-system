import requests

def test_greeting(msg):
    url = "http://127.0.0.1:5001/api/chat"
    try:
        response = requests.post(url, json={"message": msg})
        print(f"Input: {msg}")
        print(f"Output: {response.json().get('reply')}")
        print("-" * 20)
    except Exception as e:
        print(f"Error testing {msg}: {e}")

if __name__ == "__main__":
    print("Testing greetings...")
    test_greeting("Hi")
    test_greeting("Hello")
    test_greeting("Namaste")
    test_greeting("I am in danger") # This should hit the AI or fail with the new error message
