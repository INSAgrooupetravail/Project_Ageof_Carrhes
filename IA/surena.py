import math

from IA import perception as P
from IA.generaux import GeneralTactique, Vue, PARTHES

ESPACEMENT_ARCHERS = 1.0
ESPACEMENT_CATAS = 0.6


class Surena(GeneralTactique):
    """Général parthe : les archers harcèlent, les cataphractaires chargent dans les trous."""
    nom = "SURENA"

    def __init__(self, equipe: str = PARTHES, taille_escadron: int = 5, seuil_trou: int = 3,
                 distance_harcelement: float = 7.5):
        super().__init__(equipe)
        self.taille_escadron = taille_escadron
        self.seuil_trou = seuil_trou                # au plus tant de légionnaires sur la route = un trou
        self.distance_harcelement = distance_harcelement
        self.escadrons = []
        self.catas = None
        self.charge_depuis = None
        self.effectif_avant_charge = 0

    def organiser(self, vue: Vue, temps: float) -> None:
        archers = [u for u in vue.archers if u.equipe == self.equipe]
        catas = [u for u in vue.cataphractaires if u.equipe == self.equipe]
        n = max(1, round(len(archers) / self.taille_escadron))
        for i, unites in enumerate(self.decouper(archers, n, 0.0)):
            if unites:
                escadron = self.nouveau_groupe(f"Escadron {i + 1}", unites, "ligne", ESPACEMENT_ARCHERS,
                                               role="archers", posture="harceler")
                self.escadrons.append(escadron)
        if catas:
            self.catas = self.nouveau_groupe("Cataphractaires", catas, "coin", ESPACEMENT_CATAS,
                                             role="choc", posture="engager")
        self.noter(temps, f"organisation : {len(self.escadrons)} escadron(s) d'archers, "
                          f"{len(catas)} cataphractaires", "harceler puis charger dans les trous")

    def reflechir(self, vue: Vue, temps: float) -> None:
        trebuchets = [u for u in vue.trebuchets if u.equipe != self.equipe]
        legionnaires = [u for u in vue.legionnaires if u.equipe != self.equipe]
        if not trebuchets:
            return
        cible = P.centre(trebuchets)

        # 1. Les archers tournent autour des trébuchets, à portée de tir.
        escadrons = [e for e in self.escadrons if self.effectif(e)]
        decalage = temps * 0.05                     # rotation lente : pression de plusieurs côtés
        for i, escadron in enumerate(escadrons):
            a = decalage + 2 * math.pi * i / max(1, len(escadrons))
            point = (cible[0] + self.distance_harcelement * math.cos(a),
                     cible[1] + self.distance_harcelement * math.sin(a))
            point = P.borner_hors_du_cercle(point, (0.0, 0.0), 4.5)   # rester hors des falaises
            self.diriger(escadron, *point)
            self.ordonner(temps, escadron, "harceler les trébuchets",
                          "forcer les Romains à se serrer ou à s'étendre")

        # 2. Les cataphractaires cherchent un trou vers un trébuchet.
        if self.catas is None or not self.effectif(self.catas):
            return
        catas = self.catas
        depart = (catas.ancre_x, catas.ancre_y)
        meilleur, bloqueurs = None, math.inf
        for t in trebuchets:
            n = len(P.dans_le_couloir(depart, (t.x, t.y), legionnaires, 1.2))
            if n < bloqueurs:
                meilleur, bloqueurs = t, n

        if self.charge_depuis is not None:
            pertes = 1 - self.effectif(catas) / max(1, self.effectif_avant_charge)
            if pertes > 0.4 or not catas.cible or not catas.cible.vivant:
                self.charge_depuis = None
                catas.posture, catas.cible = "engager", None
                self.ordonner(temps, catas, "se replier", "charge trop coûteuse ou cible détruite")
            return
        if bloqueurs <= self.seuil_trou:
            self.charge_depuis, self.effectif_avant_charge = temps, self.effectif(catas)
            catas.posture, catas.cible = "charger", meilleur
            self.ordonner(temps, catas, "charger un trébuchet", f"trou trouvé : {bloqueurs} légionnaire(s) sur la route")
            return

        # Pas de trou : attendre du côté le moins défendu, hors de portée des légionnaires.
        ouvertures = P.ouvertures(cible, 10.0, legionnaires)
        _, point, _ = max(ouvertures, key=lambda o: o[2])
        point = P.borner_hors_du_cercle(point, (0.0, 0.0), 4.5)
        self.diriger(catas, *point)
        catas.posture, catas.laisse = "engager", 2.0
        self.ordonner(temps, catas, "attendre un trou", "la route vers les trébuchets est bloquée")