import requests
from config import API_TOKEN, BASE_URL

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
}

SYSTEM = "X1-YZ12"

def get_waypoints(system):
    url = f"{BASE_URL}/systems/{system}/waypoints"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]

def main():
    waypoints = get_waypoints(SYSTEM)

    print(f"Waypoints en el sistema {SYSTEM}:\n")
    for wp in waypoints:
        symbol = wp["symbol"]
        wtype = wp["type"]  # tipo real del waypoint

        if wtype in ["ASTEROID", "ASTEROID_FIELD", "ENGINEERED_ASTEROID"]:
            print(f"🪨 {symbol} - {wtype}  (MINABLE)")
        else:
            print(f"• {symbol} - {wtype}")

if __name__ == "__main__":
    main()
