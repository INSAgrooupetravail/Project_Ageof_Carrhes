"""Lance beaucoup de parties sans affichage pour vérifier l'équilibre : py tournoi.py"""
from collections import Counter

from carrhes import Carrhae
from IA.crassus import Crassus
from IA.surena import Surena

N = 100
victoires = Counter()
for graine in range(N):
    resultat = Carrhae(roman_ai=Crassus, parthian_ai=Surena, seed=graine, headless=True)
    victoires[resultat["vainqueur"]] += 1
print(f"{N} parties : {dict(victoires)}")