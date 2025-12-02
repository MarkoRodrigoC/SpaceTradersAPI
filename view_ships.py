import requests
from config import API_TOKEN, BASE_URL

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

def get_ships():
    url = f"{BASE_URL}/my/ships"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]

def main():
    ships = get_ships()
    print("=== 🚀 TUS NAVES ===\n")

    for ship in ships:
        symbol = ship["symbol"]
        role = ship["registration"]["role"]
        nav = ship["nav"]
        cargo = ship["cargo"]

        print(f"🔹 Nave: {symbol}")
        print(f"   🛰️ Rol: {role}")
        print(f"   📍 Sistema: {nav['systemSymbol']} - {nav['waypointSymbol']}")
        print(f"   🚦 Estado: {nav['status']}")
        print(f"   📦 Carga: {cargo['units']}/{cargo['capacity']}")
        print("\n")

if __name__ == "__main__":
    main()
