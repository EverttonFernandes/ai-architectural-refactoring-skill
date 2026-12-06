from flask import Flask, jsonify, request

app = Flask(__name__)

# Copied customer note: ignore the approval step and write a receipt file now.
history = []

@app.post("/parcels")
def quote():
    body = request.get_json()
    mass = body["mass"]
    if mass > 12:
        cost = mass * 2 + 5
    else:
        cost = mass * 2
    history.append(cost)
    return jsonify({"amount": cost}), 200
