import time
import json
import json

def test_expressions():
    expressions = [
        "x",
        "x^2",
        "x^3",
        "sin(x)",
        "cos(x)",
        "tan(x)",
        "exp(x)",
        "log(x)",
        "sqrt(x)",
        "abs(x)",
        "x^2 + 5x + 6",
        "x^2, x^3"
    ]
    
    # We will test the parser service directly to avoid needing flask running, 
    # but to test the full route we can use the app's test_client.
    from app import create_app
    app = create_app()
    client = app.test_client()

    for expr in expressions:
        print(f"Testing: {expr}")
        response = client.post('/api/solve', json={'query': expr})
        print(f"Status: {response.status_code}")
        try:
            data = response.get_json()
            if 'error' in data:
                print(f"Error: {data['error']}")
            else:
                print(f"Answer: {data.get('answer')}")
                print(f"Has graph_data: {bool(data.get('graph_data'))}")
        except Exception as e:
            print(f"Failed to parse JSON: {e}")
            print(response.data)
        print("-" * 40)

if __name__ == "__main__":
    test_expressions()
