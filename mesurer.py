"""Coupe le lien Brest-Paris et mesure combien de temps le trafic est interrompu.

Lancer le labo avant : docker compose up --build --detach
"""

import re
import statistics
import subprocess
import time

ESSAIS = 3
# Nombre de paquets fixe (-c) : avec une durée (-w), ping s'arrête à la première erreur réseau.
PING_PARIS = "ping -D -i 0.02 -c {paquets} 10.2.0.10"

# Panne visible : l'interface tombe, le routeur de Brest le sait tout de suite.
# Panne silencieuse : l'interface reste active, mais "blackhole" jette tout ce qui y est envoyé.
PANNES = {
    "visible": {
        "couper": [("brest", "ip link set paris down")],
        "reparer": [("brest", "ip link set paris up")],
        "paquets": 150,
    },
    "silencieuse": {
        "couper": [
            ("brest", "tc qdisc add dev paris root blackhole"),
            ("paris", "tc qdisc add dev brest root blackhole"),
        ],
        "reparer": [
            ("brest", "tc qdisc del dev paris root"),
            ("paris", "tc qdisc del dev brest root"),
        ],
        "paquets": 350,
    },
}


def commande_dans(machine, commande):
    return ["docker", "compose", "exec", "-T", machine, "sh", "-c", commande]


def dans(machine, commande):
    """Exécute une commande dans un conteneur et renvoie ce qu'elle affiche."""
    resultat = subprocess.run(commande_dans(machine, commande), capture_output=True, text=True, check=True)
    return resultat.stdout


def couper(panne):
    for machine, commande in PANNES[panne]["couper"]:
        dans(machine, commande)


def reparer(panne):
    for machine, commande in PANNES[panne]["reparer"]:
        dans(machine, commande)


def prochain_saut(routeur, destination):
    """Renvoie le site vers lequel le routeur envoie le trafic, ou None sans route."""
    # Les interfaces portent le nom du site voisin : "... dev lyon ..." veut dire « via Lyon ».
    route = re.search(r"dev (\w+)", dans(routeur, f"ip route get {destination} || true"))
    return route.group(1) if route else None


def attendre_chemin(site):
    """Attend que le trafic entre Brest et Paris passe par ce site, dans les deux sens."""
    # "paris" désigne le lien direct : dans l'autre sens, Paris envoie donc vers Brest.
    retour_attendu = "brest" if site == "paris" else site
    limite = time.monotonic() + 60
    while time.monotonic() < limite:
        aller = prochain_saut("brest", "10.2.0.10")
        retour = prochain_saut("paris", "10.1.0.10")
        if aller == site and retour == retour_attendu:
            return
        time.sleep(0.5)
    raise TimeoutError(f"Le trafic ne passe pas par {site} après 60 secondes.")


def plus_long_silence(sortie_ping):
    """Renvoie le plus long temps, en secondes, entre deux réponses au ping."""
    # Avec -D, chaque réponse commence par l'heure de réception : [1700000000.123456]
    heures = [float(h) for h in re.findall(r"^\[([\d.]+)\].*time=", sortie_ping, re.MULTILINE)]
    return max(suivante - heure for heure, suivante in zip(heures, heures[1:]))


def mesurer(panne):
    """Coupe le lien pendant un ping continu et renvoie la durée de l'interruption."""
    attendre_chemin("paris")
    commande = PING_PARIS.format(paquets=PANNES[panne]["paquets"])
    ping = subprocess.Popen(commande_dans("poste-brest", commande), stdout=subprocess.PIPE, text=True)
    time.sleep(1)
    try:
        couper(panne)
        sortie, _ = ping.communicate()
        attendre_chemin("lyon")
    finally:
        reparer(panne)
    # Par Lyon, il y a un routeur de plus : le TTL des réponses passe de 62 à 61.
    if "ttl=61" not in sortie:
        raise RuntimeError("Le trafic n'a pas repris pendant le ping : mesure impossible.")
    return plus_long_silence(sortie)


def main():
    for panne in PANNES:
        durees = [mesurer(panne) for _ in range(ESSAIS)]
        print(f"Panne {panne} : médiane {statistics.median(durees):.2f} s", end="")
        print(f" (essais : {', '.join(f'{d:.2f}' for d in durees)})")
    attendre_chemin("paris")
    print("Lien réparé : le trafic passe de nouveau directement par Paris.")


if __name__ == "__main__":
    main()
