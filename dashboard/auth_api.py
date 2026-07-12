from flask import Flask, request, jsonify
from flask_cors import CORS

app = Flask(__name__)
CORS(app)  # Allow React to call this API

# Demo user database (replace with real DB later)
USERS = {
    "ADMIN-001": {
        "password": "secure123",
        "token": "123456"
    }
}

@app.route('/api/login', methods=['POST'])
def login():
    data = request.json
    operator_id = data.get('operatorId')
    password = data.get('password')
    token = data.get('securityToken')

    user = USERS.get(operator_id)
    if not user:
        return jsonify({"success": False, "message": "Operator not found"}), 401

    if user["password"] != password or user["token"] != token:
        return jsonify({"success": False, "message": "Invalid credentials"}), 401

    # In a real app, generate a JWT or session token here
    return jsonify({
        "success": True,
        "message": "Login successful",
        "session_token": "fake-jwt-token"
    })

if __name__ == '__main__':
    app.run(port=5000, debug=True)