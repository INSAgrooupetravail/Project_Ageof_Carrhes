
import random




from base_systeme.map_systeme import map as Carte
from IA.generaux import DEPLACER, ATTAQUER, ARRETER, CHANGER_MODE
from moteur_de_jeu.Generation_systeme import Generation_systeme

PAS = 0.1                    # pas de temps fixe de la simulation (secondes)
DUREE_SANS_DEGATS = 60       # match nul : plus aucun dégât pendant 60 s une fois le combat commencé
DELAI_PREMIER_COMBAT = 180   # match nul : aucun dégât du tout pendant les 3 premières minutes
DUREE_MAX = 15 * 60  


#def mettre_a_jour_unite(unite, delta, simu)
#   unite.update(delta, simu.unites)

#def mettre_a_jour_formation(formation, delta)
#   formation.update(delta)


class Simulation:
    def __init__(self, general_rouge, general_bleu, n_legionnaires=60, n_cataphractaires=20,
                 n_archers=20, n_trebuchets=3, depart_romain="W", graine=None):
        if graine is not None:
            random.seed(graine)          # la précision des trébuchets utilise random
        self.liste_units = []
        self.carte = Carte()
        self.generaux = [general_rouge, general_bleu]
        self.nb_iteration = 0
        self.temps = 0.0
        self.vainqueur = None            # "rouge", "bleue" ou "nul"
        self.morts = []                  # (temps, id, type, équipe) dans l'ordre des décès
        self._reserve = 0.0
        self._pv_total = None
        self._dernier_degat = None
        Generation_systeme().charger_scenario(self.liste_units, n_legionnaires, n_cataphractaires,
                                              n_archers, n_trebuchets, depart_romain, graine)


    def is_game_over_set_winner(self, units: list):
        if self.vainqueur is not None:
            return True
        chateau = next((u for u in units if u.type == "chateau"), None)
        if chateau is not None and not chateau.vivant:
            self.vainqueur = "rouge"
            return True
        trebuchets = [u for u in units if u.type == "trebuchet"]
        if trebuchets and all(not t.vivant for t in trebuchets):
            self.vainqueur = "bleue"
            return True
        # Match nul si plus personne ne fait de dégâts.
        pv = sum(u.pv for u in units if u.vivant)
        if self._pv_total is not None and pv < self._pv_total:
            self._dernier_degat = self.temps
        self._pv_total = pv
        if self._dernier_degat is None:
            bloque = self.temps >= DELAI_PREMIER_COMBAT
        else:
            bloque = self.temps - self._dernier_degat >= DUREE_SANS_DEGATS
        if bloque or self.temps >= DUREE_MAX:
            self.vainqueur = "nul"
            return True
        return False


    def boucle_simulation(self, dt: float):
        """À appeler à chaque tick avec le dt de la clock. Avance par pas fixes de PAS secondes.
        Renvoie le vainqueur ("rouge", "bleue", "nul") ou None si la partie continue."""
        self._reserve += min(dt, 1.0)
        while self._reserve >= PAS and self.vainqueur is None:
            self._reserve -= PAS
            self.un_pas(PAS)
        return self.vainqueur

    def un_pas(self, dt: float):
        entites = self.liste_units

        # 1. Fin de partie
        if self.is_game_over_set_winner(entites):
            return

        # 2. Décisions des IA (lecture seule)
        ordres = []
        for general in self.generaux:
            ordres += general.decider(entites, self.temps) or []

        # 3. Application des ordres
        self.appliquer_ordres(ordres)

        # 4. Physique
        vivants_avant = [u for u in entites if u.vivant]
        for u in vivants_avant:
            u.actualiser_le_cooldown(dt)
            if hasattr(u, "actualiser_mode"):
                u.actualiser_mode(dt)
            u.actualiser_animation_time(dt, entites)
            if hasattr(u, "avancer"):
                u.avancer(dt, entites, self.carte)

        # 5. Shield wall pour tous les légionnaires
        for u in entites:
            if u.vivant and hasattr(u, "activer_shield_wall"):
                u.activer_shield_wall(entites)

        self.temps += dt
        self.nb_iteration += 1
        for u in vivants_avant:
            if not u.vivant:
                self.morts.append((round(self.temps, 1), u.id, u.type, u.equipe))

    def appliquer_ordres(self, ordres: list):
        par_id = {u.id: u for u in self.liste_units if u.vivant}
        for ordre in ordres:
            if not ordre:
                continue
            action, unite = ordre[0], par_id.get(ordre[1])
            if unite is None:
                continue                                        # unité morte ou id inconnu
            if action == DEPLACER and len(ordre) == 4 and hasattr(unite, "definir_destination"):
                unite.definir_destination(float(ordre[2]), float(ordre[3]))
            elif action == ARRETER and hasattr(unite, "definir_destination"):
                unite.definir_destination(unite.x, unite.y)
            elif action == CHANGER_MODE and hasattr(unite, "initialiser_changer_mode"):
                if not unite.changer_mode:
                    unite.initialiser_changer_mode()
            elif action == ATTAQUER and len(ordre) == 3:
                self._attaquer(unite, par_id.get(ordre[2]))

    def _attaquer(self, unite, cible):
        if cible is None:
            return
        if unite.peut_attaquer(cible):
            unite.lancement_animation(cible)
            if hasattr(unite, "definir_destination"):
                unite.definir_destination(unite.x, unite.y)     # on s'arrête pour frapper
        elif hasattr(unite, "definir_destination") and unite.type != "trebuchet":
            unite.definir_destination(cible.x, cible.y)         # trop loin : on va au contact

    def resultat(self) -> dict:
        """Données de fin de partie demandées par le sujet."""
        noms = {"rouge": "romains", "bleue": "parthes", "nul": "nul", None: "en cours"}
        return {
            "vainqueur": noms[self.vainqueur],
            "duree": round(self.temps, 1),
            "unites": [{"id": u.id, "type": u.type, "equipe": u.equipe, "vivant": u.vivant,
                        "pv": max(0, u.pv), "x": round(u.x, 2), "y": round(u.y, 2)}
                       for u in self.liste_units],
            "morts": list(self.morts),
            "journal": {g.nom + " (" + g.equipe + ")": g.lignes_journal() for g in self.generaux},
        }