
import time
import requests
from config import API_TOKEN, BASE_URL

HEADERS = {
    "Authorization": f"Bearer {API_TOKEN}",
    "Content-Type": "application/json"
}

SHIP_SYMBOL = "ARQUI-1"           
MINING_POINT = "X1-YZ12-AA5F"     
SELL_POINT = "X1-YZ12-A1"        


def get_ship(ship_symbol: str):
    """Obtiene la información completa de una nave."""
    url = f"{BASE_URL}/my/ships/{ship_symbol}"
    res = requests.get(url, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]


def orbit_ship(ship_symbol: str):
    """Pone la nave en órbita (necesario para minar o navegar)."""
    url = f"{BASE_URL}/my/ships/{ship_symbol}/orbit"
    res = requests.post(url, json={}, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]


def dock_ship(ship_symbol: str):
    """Aterriza/dockea la nave (necesario para vender o para repostar)."""
    url = f"{BASE_URL}/my/ships/{ship_symbol}/dock"
    res = requests.post(url, json={}, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]


def refuel_ship(ship_symbol: str):
    """Recarga combustible de la nave en el waypoint actual (debe haber mercado con fuel)."""
    url = f"{BASE_URL}/my/ships/{ship_symbol}/refuel"
    res = requests.post(url, json={}, headers=HEADERS)
    res.raise_for_status()
    data = res.json()["data"]
    fuel = data.get("fuel", {})
    print(f"⛽ Combustible actual: {fuel.get('current')} / {fuel.get('capacity')}")
    return data


def extract_resources(ship_symbol: str):
    """Realiza una extracción de recursos."""
    url = f"{BASE_URL}/my/ships/{ship_symbol}/extract"
    res = requests.post(url, json={}, headers=HEADERS)
    res.raise_for_status()
    return res.json()["data"]


def sell_cargo(ship_symbol: str, good: str, units: int):
    """Vende una cantidad de un recurso en el mercado. 
       Si el bien no está listado en el mercado, lo ignora.
    """
    url = f"{BASE_URL}/my/ships/{ship_symbol}/sell"
    payload = {
        "symbol": good,
        "units": units
    }
    try:
        res = requests.post(url, json=payload, headers=HEADERS)
        res.raise_for_status()
    except requests.HTTPError as e:
        if e.response is not None and e.response.status_code == 400:
            try:
                err_json = e.response.json()
                err_code = err_json.get("error", {}).get("code")
            except Exception:
                err_code = None

            # 4602 = trade good no listado en ese mercado
            if err_code == 4602:
                print(f"⚠️ No se puede vender {good} en este mercado. Se omite.")
                return None
        # Si es otro error, lo relanzamos
        raise

    return res.json()["data"]



def navigate_to(ship_symbol: str, destination: str):
    """Navega a otro waypoint dentro del sistema actual.
       Si no hay suficiente combustible, intenta repostar y reintenta una vez.
    """
    url = f"{BASE_URL}/my/ships/{ship_symbol}/navigate"
    payload = {"waypointSymbol": destination}

    try:
        res = requests.post(url, json=payload, headers=HEADERS)
        res.raise_for_status()
    except requests.HTTPError as e:
      
        if e.response is not None and e.response.status_code == 400:
            try:
                err_json = e.response.json()
                err_code = err_json.get("error", {}).get("code")
            except Exception:
                err_code = None

            if err_code == 4203:
                print("❗ Combustible insuficiente para navegar.")
                print("⛽ Intentando recargar combustible y reintentar...")

                ship = get_ship(ship_symbol)
                nav = ship["nav"]
                if nav["status"] != "DOCKED":
                    print("⚓ Nave no está DOCKED, dockeando para repostar...")
                    dock_ship(ship_symbol)

                refuel_ship(ship_symbol)

                # Reintentar navegación una sola vez
                res = requests.post(url, json=payload, headers=HEADERS)
                res.raise_for_status()
            else:
                # Otro error de 400
                raise
        else:
            # Otro tipo de error
            raise

    data = res.json()["data"]
    print(f"🛸 Navegando hacia {destination}...")
    fuel = data.get("fuel", {})
    consumed = fuel.get("consumed", {}).get("amount") if isinstance(fuel.get("consumed"), dict) else None
    if consumed is not None:
        print(f"⏳ Combustible consumido: {consumed}")
    return data


def show_cargo(cargo: dict):
    print(f"📦 Carga: {cargo['units']}/{cargo['capacity']}")
    if cargo["inventory"]:
        print("   Contenido:")
        for item in cargo["inventory"]:
            print(f"   • {item['symbol']}: {item['units']} u.")
    else:
        print("   (Vacío)")


def miner_loop():
    print(f"⛏️ Iniciando bot minero con la nave {SHIP_SYMBOL}")
    print("Presiona Ctrl + C para detener el bot.\n")

    while True:
        try:
            # 1) Obtener estado actual de la nave
            ship = get_ship(SHIP_SYMBOL)
            nav = ship["nav"]
            cargo = ship["cargo"]

            print("\n==============================")
            print(f"🌍 Waypoint actual: {nav['waypointSymbol']}")
            print(f"🚦 Estado actual: {nav['status']}")
            show_cargo(cargo)

            capacity = cargo["capacity"]
            units = cargo["units"]

            # 1.1) Si está en tránsito, solo esperamos
            if nav["status"] == "IN_TRANSIT":
                route = nav.get("route", {})
                arrival = route.get("arrival", "desconocida")
                print(f"⏳ La nave está en tránsito. Llegada estimada: {arrival}")
                time.sleep(10)
                continue

            # 2) Definir si estamos en modo VENTA o MINERÍA
            carga_casi_llena = units >= capacity * 0.8

            # =========================
            #   MODO VENTA (carga llena)
            # =========================
            if carga_casi_llena:
                print("\n📉 Carga casi llena, modo VENTA activado.")

                # 2.1) Si no estamos en el punto de venta, ir allí
                if nav["waypointSymbol"] != SELL_POINT:
                    print(f"🛣 Moviendo nave desde {nav['waypointSymbol']} hasta {SELL_POINT} para vender...")

                    # Para navegar, la nave debe estar en ORBIT
                    if nav["status"] == "DOCKED":
                        print("⏫ La nave está DOCKED, subiendo a ORBIT para navegar al punto de venta...")
                        orbit_ship(SHIP_SYMBOL)
                    elif nav["status"] != "IN_ORBIT":
                        print("⚠️ Estado inesperado, intentando poner la nave en ORBIT...")
                        orbit_ship(SHIP_SYMBOL)

                    navigate_to(SHIP_SYMBOL, SELL_POINT)
                    time.sleep(5)
                    continue  # Volver al inicio para que llegue / dockee

                # 2.2) Ya estamos en SELL_POINT: asegurar DOCK y vender
                if nav["status"] != "DOCKED":
                    print("⚓ Dockeando en el mercado para vender...")
                    dock_ship(SHIP_SYMBOL)
                    ship = get_ship(SHIP_SYMBOL)
                    nav = ship["nav"]

                # Refrescamos la carga antes de vender
                ship = get_ship(SHIP_SYMBOL)
                cargo_to_sell = ship["cargo"]

                print("🛒 Vendiendo carga en el mercado...")
                for item in cargo_to_sell["inventory"]:
                    good = item["symbol"]
                    u = item["units"]
                    print(f"💰 Intentando vender {u} de {good}...")
                    sell_result = sell_cargo(SHIP_SYMBOL, good, u)
                    if sell_result is None:
                        continue
                    transaction = sell_result["transaction"]
                    print(f"   Venta OK: {transaction['units']} u. de {transaction['tradeSymbol']}")
                    print(f"   Ganancia: {transaction['totalPrice']} créditos")

                # Después de vender, volvemos al loop.
                # En el próximo ciclo verá poca carga y se irá a minar.
                time.sleep(5)
                continue

            # =========================
            #   MODO MINERÍA (carga baja)
            # =========================

            # 3.1) Si no estamos en el asteroide de minería, ir allí
            if nav["waypointSymbol"] != MINING_POINT:
                print(f"🪐 No estamos en el asteroide minable. Moviendo a {MINING_POINT}...")

                # Para navegar, la nave debe estar en ORBIT
                if nav["status"] == "DOCKED":
                    print("⏫ La nave está DOCKED, subiendo a ORBIT para navegar al punto de minería...")
                    orbit_ship(SHIP_SYMBOL)
                elif nav["status"] != "IN_ORBIT":
                    print("⚠️ Estado inesperado, intentando poner la nave en ORBIT...")
                    orbit_ship(SHIP_SYMBOL)

                navigate_to(SHIP_SYMBOL, MINING_POINT)
                time.sleep(5)
                continue  # Volver al inicio del loop para recargar estado

            # 3.2) Ya estamos en el MINING_POINT: asegurarnos de estar en ORBIT
            if nav["status"] == "DOCKED":
                print("⏫ La nave está DOCKED en el asteroide, subiendo a ORBIT para minar...")
                orbit_ship(SHIP_SYMBOL)
                ship = get_ship(SHIP_SYMBOL)
                nav = ship["nav"]
                print(f"✅ Nuevo estado: {nav['status']}")

            # 3.3) Intentar extracción
            print("⛏ Realizando extracción de recursos...")
            extract_data = extract_resources(SHIP_SYMBOL)

            cooldown = extract_data["cooldown"]["remainingSeconds"]
            new_cargo = extract_data["cargo"]

            print("✅ Extracción completada.")
            print(f"   ⏳ Cooldown: {cooldown} segundos")
            show_cargo(new_cargo)

            # 3.4) Esperar cooldown antes de la siguiente acción
            wait_time = max(cooldown, 5)
            print(f"\n⏳ Esperando {wait_time} segundos antes de la siguiente acción...")
            time.sleep(wait_time)

        except requests.HTTPError as e:
            print("\n❌ Error HTTP detectado:")
            print(e)
            if e.response is not None:
                print("Respuesta del servidor:")
                print(e.response.text)
            print("⏳ Esperando 10 segundos y reintentando...")
            time.sleep(10)
        except KeyboardInterrupt:
            print("\n🛑 Bot detenido por el usuario.")
            break
        except Exception as e:
            print("\n⚠️ Error inesperado:")
            print(e)
            print("⏳ Esperando 10 segundos y reintentando...")
            time.sleep(10)



if __name__ == "__main__":
    miner_loop()
