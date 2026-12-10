import math
import random

from base_systeme.entite_systeme import Chateau, Trebuchet, Legionnaire, Cataphractaire_Elite, Archer_Cavalerie_Lourde
from moteur_de_jeu.generateur_id import generateur

# Centre de départ des Romains pour chaque coin (carte de -60 à 60, vue isométrique).
COINS = {"W": (-45.0, 45.0), "E": (45.0, -45.0), "N": (-45.0, -45.0), "S": (45.0, 45.0)}


class Generation_systeme:
    def __init__(self) -> None:
        self.gen = generateur()

    def charger_scenario(self, liste, n_legionnaires=60, n_cataphractaires=20, n_archers=20,
                         n_trebuchets=3, depart_romain="W", graine=None):
        """Remplit la liste avec les entités du scénario Carrhes."""
        liste.clear()
        hasard = random.Random(graine)

        # Château au centre ; il reste en position 0 de la liste.
        liste.append(Chateau(id=self.gen.generate(), x=0, y=0, equipe="bleue"))

        # Romains : en vrac dans un coin (les armées ne commencent pas en formation).
        cx, cy = COINS[depart_romain]
        for x, y in self._positions_en_vrac(cx, cy, n_trebuchets, 1.4, hasard):
            liste.append(Trebuchet(id=self.gen.generate(), x=x, y=y, equipe="rouge"))
        vers_coin = math.atan2(cy, cx)
        lx, ly = cx - 6 * math.cos(vers_coin), cy - 6 * math.sin(vers_coin)  # devant les trébuchets
        for x, y in self._positions_en_vrac(lx, ly, n_legionnaires, 0.8, hasard):
            liste.append(Legionnaire(id=self.gen.generate(), x=x, y=y, equipe="rouge"))

        # Parthes : à 10-20 du château, entre lui et les Romains.
        positions = self._positions_parthes(n_cataphractaires + n_archers, vers_coin, hasard)
        for x, y in positions[:n_cataphractaires]:
            liste.append(Cataphractaire_Elite(id=self.gen.generate(), x=x, y=y, equipe="bleue"))
        for x, y in positions[n_cataphractaires:]:
            liste.append(Archer_Cavalerie_Lourde(id=self.gen.generate(), x=x, y=y, equipe="bleue"))

    def _positions_en_vrac(self, cx, cy, n, pas, hasard):
        """n positions sur une grille un peu bouscule centre sur (cx, cy)"""
        cote = max(1, math.ceil(math.sqrt(n)))
        positions = []
        for i in range(n):
            ligne, colonne = divmod(i, cote)
            x = cx + (colonne - (cote - 1) / 2) * pas + hasard.uniform(-0.15, 0.15) * pas
            y = cy + (ligne - (cote - 1) / 2) * pas + hasard.uniform(-0.15, 0.15) * pas
            positions.append((x, y))
        return positions

    def _positions_parthes(self, n, direction, hasard):
        """n positions sur des arcs de rayon 10 a 20 tournes vers les romains sans chevauchement"""
        positions = []
        rayon = 11.0
        while len(positions) < n:
            nombre = int(rayon * math.radians(110) / 1.0)
            for k in range(nombre):
                if len(positions) == n:
                    break
                a = direction + math.radians(-55 + 110 * (k + 0.5) / nombre)
                r = rayon + hasard.uniform(-0.2, 0.2)
                positions.append((r * math.cos(a), r * math.sin(a)))
            rayon += 1.5
        hasard.shuffle(positions)
        return positions