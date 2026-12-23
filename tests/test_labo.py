"""Teste le réseau du labo. Lancer "docker compose up --build --detach" avant."""

import unittest

from mesurer import PANNES, attendre_chemin, couper, dans, reparer


class TestLabo(unittest.TestCase):
    def test_tous_les_sites_se_joignent(self):
        attendre_chemin("paris")
        for depart in ("brest", "paris", "lyon"):
            for adresse in ("10.1.0.10", "10.2.0.10", "10.3.0.10"):
                dans(f"poste-{depart}", f"ping -c 1 -w 5 {adresse}")  # erreur si pas de réponse

    def test_le_trafic_contourne_la_panne_puis_revient(self):
        for panne in PANNES:
            with self.subTest(panne=panne):
                attendre_chemin("paris")
                couper(panne)
                try:
                    attendre_chemin("lyon")
                    dans("poste-brest", "ping -c 1 -w 5 10.2.0.10")
                finally:
                    reparer(panne)
                attendre_chemin("paris")


if __name__ == "__main__":
    unittest.main()
