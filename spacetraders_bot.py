# spacetraders_bot.py
import requests
from config import API_TOKEN, BASE_URL

# Cabeceras para autenticarnos con la API
HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

def get_agent():
    """Obtiene la información básica de tu agente."""
    url = f"{BASE_URL}/my/agent"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()  # lanza error si la respuesta es 4xx/5xx
    return res.json()

def get_ships():
    """Obtiene la lista de tus naves."""
    url = f"{BASE_URL}/my/ships"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()
    return res.json()

def main():
    print("🔭 Probando conexión con SpaceTraders...\n")

    try:
        # Datos del agente
        agent_data = get_agent()
        print("👤 Datos de tu agente:")
        print(agent_data)

        # Datos de naves
        ships_data = get_ships()
        print("\n🚀 Tus naves:")
        print(ships_data)

    except requests.HTTPError as e:
        print("❌ Error al llamar a la API:")
        print(e)
        if e.response is not None:
            print("\nRespuesta del servidor:")
            print(e.response.text)

if __name__ == "__main__":
    main()
