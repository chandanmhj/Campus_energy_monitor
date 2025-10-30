from flask import Flask, request, jsonify, render_template
import sqlite3
from flask_cors import CORS
import google.generativeai as genai

app = Flask(__name__)
CORS(app)

# 🔑 Configure Gemini via API key (replace with your real key)
genai.configure(api_key="AIzaSyC-HeYbWDZqww36BJ7cjucSjZuXdX2OCRo")

# 📂 Initialize SQLite database
def init_db():
    conn = sqlite3.connect("database.db")
    conn.execute("""
        CREATE TABLE IF NOT EXISTS energy_data (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            building TEXT NOT NULL,
            date TEXT NOT NULL,
            units REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()

# 🌐 Routes
@app.route("/")
def home():
    return render_template("index.html")

# Fetch all energy data
@app.route("/api/data", methods=["GET"])
def get_data():
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute("SELECT date, building, units FROM energy_data ORDER BY date ASC")
    rows = cursor.fetchall()
    conn.close()
    return jsonify([{"date": r[0], "building": r[1], "units": r[2]} for r in rows])

# Add new energy data
@app.route("/api/data", methods=["POST"])
def add_data():
    data = request.json
    conn = sqlite3.connect("database.db")
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO energy_data (date, building, units) VALUES (?, ?, ?)",
        (data["date"], data["building"], data["units"])
    )
    conn.commit()
    conn.close()
    return jsonify({"message": "Record added"}), 201

# 🤖 Chatbot endpoint
@app.route("/api/chat", methods=["POST"])
def chat():
    payload = request.json
    user_msg = payload.get("message", "")

    try:
        db_response = ""
        highest_building_info = ""

        # 1️⃣ Check if user asked about "energy" or "consumption"
        if any(keyword in user_msg.lower() for keyword in ["energy", "consumption", "units"]):
            conn = sqlite3.connect("database.db")
            cursor = conn.cursor()

            # Total consumption per building
            cursor.execute("SELECT building, SUM(units) FROM energy_data GROUP BY building")
            rows = cursor.fetchall()
            conn.close()

            if rows:
                db_response = "Energy consumption data per building:\n"
                max_units = 0
                max_building = ""
                for row in rows:
                    building, units = row
                    db_response += f"- {building}: {units} units\n"
                    if units > max_units:
                        max_units = units
                        max_building = building
                highest_building_info = f"The building with highest consumption is {max_building} ({max_units} units)."

        # 2️⃣ Add professional prompt + energy-saving tips
        energy_tips = (
            "Energy-saving tips:\n"
            "1. Turn off unused lights and equipment.\n"
            "2. Use energy-efficient appliances.\n"
            "3. Monitor daily energy usage and set targets.\n"
            "4. Optimize heating/cooling schedules.\n"
        )

        prompt = (
            f"You are a professional energy assistant. Answer clearly and concisely.\n"
            f"User question: {user_msg}\n\n"
            f"Database info:\n{db_response}\n"
            f"{highest_building_info}\n\n"
            f"{energy_tips}\n"
            f"Answer the question using the data above. If no data is provided, answer normally."
        )

        # 3️⃣ Call Gemini 1.5 Flash
        model = genai.GenerativeModel("gemini-1.5-flash")
        response = model.generate_content(prompt)

        # 4️⃣ Extract response safely
        assistant_msg = response.text if response and hasattr(response, "text") else "⚠️ No response from model"

    except Exception as e:
        assistant_msg = f"Error: {str(e)}"

    return jsonify({"reply": assistant_msg})

# 🚀 Run server
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
