#!/usr/bin/env python3
# Obtener los datos de los mensajes con WARNING, evitando duplicados

import os, re, datetime, json

# ---------------- CONFIGURACIÓN ----------------
LOG_DIR = r"E:\ProyectosPersonales\ProyectoEnvioSMS\SimulacionDeServidores\ServidorLinux\var\mon01"
LOG_PREFIX = "m_infra_"
STATE_FILE = os.path.join(os.getcwd(), "last_processed.txt")  # Archivo auxiliar para guardar último timestamp procesado

# Severidades en orden de importancia
SEV_ORDER = {
    "DEBUG": 0,
    "INFO": 1,
    "WARNING": 2,
    "ERROR": 3
}

LINE_RE = re.compile(
    r'^(?P<ts>\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z)\s+\[(?P<sev>[^\]]+)\]\s+(?P<torre>\d+)\s+(?P<code>\d+)\s+(?P<msg>.+)$',
    re.IGNORECASE
)

# ---------------- FUNCIONES ----------------
def find_current_log():
    """Busca el archivo de log del día actual o el más reciente."""
    today = datetime.date.today().strftime("%Y-%m-%d")
    path = os.path.join(LOG_DIR, f"{LOG_PREFIX}{today}.log")
    if os.path.exists(path):
        return path

    # Si no existe el de hoy, tomar el último disponible
    files = [
        os.path.join(LOG_DIR, n)
        for n in os.listdir(LOG_DIR)
        if n.startswith(LOG_PREFIX)
    ]
    return sorted(files)[-1] if files else None


def load_last_timestamp():
    """Lee el último timestamp procesado desde STATE_FILE."""
    if os.path.exists(STATE_FILE):
        with open(STATE_FILE, "r") as f:
            return f.read().strip()
    return None


def save_last_timestamp(ts):
    """Guarda el último timestamp procesado en STATE_FILE."""
    with open(STATE_FILE, "w") as f:
        f.write(ts)


def parse_log(path, last_ts=None):
    """Lee el log y devuelve eventos relevantes posteriores a last_ts."""
    events = []
    max_ts = last_ts

    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        for line in f:
            m = LINE_RE.match(line)
            if not m:
                continue

            ts = m.group('ts')
            sev = m.group('sev').upper()
            msg = m.group('msg')
            sev_value = SEV_ORDER.get(sev, 0)

            if sev_value >= SEV_ORDER["WARNING"] and ("energ" in msg.lower()):
                # Filtrar solo los nuevos
                if last_ts and ts <= last_ts:
                    continue

                events.append({
                    "timestamp": ts,
                    "torre": m.group('torre'),
                    "code": m.group('code'),
                    "severity": sev,
                    "message": msg
                })

                if not max_ts or ts > max_ts:
                    max_ts = ts

    return events, max_ts


def main():
    """Función principal: detecta log, analiza y devuelve JSON."""
    logpath = find_current_log()
    if not logpath:
        print("[]")
        return

    last_ts = load_last_timestamp()
    events, max_ts = parse_log(logpath, last_ts)

    if max_ts and (not last_ts or max_ts > last_ts):
        save_last_timestamp(max_ts)

    print(json.dumps(events))


# ---------------- EJECUCIÓN ----------------
if __name__ == "__main__":
    main()
