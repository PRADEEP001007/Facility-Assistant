"""Optional: add a few sample incidents so the dashboard isn't empty.
Run with:  python seed_data.py"""
from tools import create_incident

SAMPLES = [
    ("HVAC", "Block A, Floor 2, Room 204", "AC leaking water onto the carpet", "Medium", "Priya"),
    ("Electrical", "Block B, Floor 3, near pantry", "Sparks coming from a wall socket", "High", "Arun"),
    ("IT/Network", "Block A, Floor 1, Finance team", "Wi-Fi not working for the whole team", "High", "Meena"),
    ("Cleaning", "Block C, Ground floor washroom", "Washroom needs cleaning, bins overflowing", "Low", None),
    ("Elevator", "Block B, Lift 2", "Lift stops between floors and makes grinding noise", "Medium", "Karthik"),
]

if __name__ == "__main__":
    for s in SAMPLES:
        r = create_incident(*s)
        print(r["incident"]["incident_id"], r["incident"]["priority"], r["incident"]["assigned_team"])