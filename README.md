# RouteLab

[![Tests](https://github.com/mcharbi00/routelab/actions/workflows/ci.yml/badge.svg)](https://github.com/mcharbi00/routelab/actions/workflows/ci.yml)

Que se passe-t-il quand un lien tombe entre deux sites d'une entreprise ? RouteLab simule un réseau de trois sites, coupe un lien et mesure combien de temps le trafic est interrompu avant de passer par un autre chemin.

Les trois routeurs utilisent [FRRouting](https://frrouting.org/), un logiciel de routage libre, et le protocole OSPF.

```mermaid
flowchart TB
    PB[poste-brest<br>10.1.0.10] --- B((Brest))
    PP[poste-paris<br>10.2.0.10] --- P((Paris))
    PL[poste-lyon<br>10.3.0.10] --- L((Lyon))
    B ---|lien coupé pendant le test| P
    B --- L
    P --- L
```

En temps normal, Brest joint Paris directement. Si ce lien tombe, OSPF fait passer le trafic par Lyon.

## Résultats mesurés

![Sortie du script de mesure](docs/mesure.png)

| Type de panne | Plus long silence (médiane) | Les 3 essais |
|---|---|---|
| Visible | 0,04 s | 0,04 / 0,03 / 0,04 s |
| Silencieuse | 3,37 s | 3,34 / 3,59 / 3,37 s |

*Mesures du 22 décembre 2026, avec FRRouting 10.3 dans Docker, sur un Mac Apple Silicon. Elles varient d'une exécution à l'autre.*

**Pourquoi un tel écart ?**

- **Panne visible :** l'interface tombe, donc le routeur de Brest le sait tout de suite et prévient les autres. L'interruption est trop courte pour ce test, qui envoie un ping toutes les 0,02 s environ : il faut lire « moins de 0,05 s », pas une valeur exacte.
- **Panne silencieuse :** l'interface semble active, mais plus rien ne passe. Les routeurs s'en rendent compte quand ils ne reçoivent plus de message « hello » pendant 4 secondes. Le dernier hello datant de moins d'une seconde avant la coupure, on attend entre 3 et 4 secondes environ.

## Lancer le labo

Il faut Docker Engine 28.1 ou plus récent (avec Compose 2.36 ou plus récent) et Python 3. Rien d'autre n'est installé sur votre machine.

```bash
docker compose up --build --detach
python3 mesurer.py                           # environ une minute
python3 -m unittest tests.test_labo          # tests sur le labo
python3 -m unittest tests.test_mesurer       # test du calcul, sans Docker
docker compose down
```

Pour explorer à la main :

```bash
docker compose exec brest vtysh -c "show ip ospf neighbor"   # les voisins OSPF
docker compose exec brest ip route                           # la table de routage
```

## Architecture

| Fichier | Rôle |
|---|---|
| `compose.yml` | Les 3 routeurs, les 3 postes et les 6 réseaux |
| `routeurs/*.conf` | La configuration OSPF de chaque routeur |
| `mesurer.py` | Coupe le lien, mesure l'interruption, répare |
| `tests/` | Vérifie que les sites se joignent et que le trafic contourne la panne |

**Comment la mesure fonctionne :** un poste de Brest envoie un ping toutes les 0,02 s environ à un poste de Paris. Le script coupe le lien pendant ce temps, puis cherche le plus long silence entre deux réponses. Il vérifie aussi que des réponses sont passées par Lyon (leur TTL baisse de 1), sinon la mesure est refusée.

## Choix techniques

- **Les interfaces portent le nom du site voisin.** `ip route` affiche `dev lyon` au lieu de `dev eth1`, ce qui se lit tout seul.
- **Hello à 1 s et délai de panne à 4 s.** Les valeurs habituelles d'OSPF sont 10 s et 40 s : la panne silencieuse durerait bien plus longtemps. En contrepartie, des délais courts envoient plus de messages et supportent moins bien un lien instable.
- **Liens en mode point à point.** Avec deux routeurs par lien, il est inutile d'élire un routeur principal (DR).
- **Pas de route par défaut sur les routeurs.** Le trafic ne peut donc pas contourner OSPF en passant par Docker.

## Limites

- Les liens sont virtuels : pas de latence, pas de débit limité, pas de matériel réel.
- Il n'y a que 3 essais par type de panne.
- Le réseau est petit. Sur un grand réseau, OSPF aurait plus de calculs à faire.
- La coupure testée est toujours entre Brest et Paris.
- Les échanges OSPF ne sont pas authentifiés.

## Améliorations possibles

- Ajouter BFD, un protocole fait pour détecter plus vite les pannes silencieuses.
- Comparer plusieurs réglages des délais OSPF.
- Relier le réseau à un opérateur simulé avec BGP.

## Licence

[MIT](LICENSE)
