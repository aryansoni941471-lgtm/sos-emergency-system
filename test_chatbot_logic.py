import requests
import json

def test_chat():
    url = "http://127.0.0.1:5000/api/chat"
    payload = {"message": "Hello, how can you help me in an emergency?"}
    headers = {"Content-Type": "application/json"}

    print(f"Sending request to {url}...")
    try:
        # Note: This assumes the app is running locally.
        # Since I cannot start the server and wait for it, I will just test the logic via a script that imports app.py
        # But importing app.py might trigger database/socketio setup.
        # Let's try a simpler approach: run a script that mocks the request context.
        pass
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    # Instead of making a real request, let's just run a script that uses the logic from app.py directly
    from app import app
    with app.test_client() as client:
        print("Testing /api/chat logic...")
        response = client.post('/api/chat', 
                             data=json.dumps({"message": "Bhai, mujhe chot lag gayi hai, kya karoon?"}),
                             content_type='application/json')
        print(f"Status Code: {response.status_code}")
        print("Response Content:")
        print(response.get_json())
