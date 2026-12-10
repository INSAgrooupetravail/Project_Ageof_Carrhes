import math

from IA import perception as P
from IA.generaux import (GeneralTactique, Vue, PARTHES, ATTAQUER, LEGIONNAIRE, TREBUCHET,
                         STAT_ARMURE_LEGIONNAIRE, a_portee)

RESERVE, APPROCHE, ASSAUT, REPLI = "réserve", "approche", "assaut", "repli"
NOMS_AILES = ["Aile gauche", "Aile droite", "Aile du centre", "Aile de réserve"]


class Surena(GeneralTactique):
    nom = "SURENA"

    def __init__(self, equipe: str = PARTHES, agressivite: float = 50, prudence: float = 50,
                 n_ailes: int = 2, n_lances: int = None, carte=None, logger=None):
        super().__init__(equipe, carte, logger)
        self.agressivite = agressivite
        self.prudence = prudence
        self.n_ailes = n_ailes
        self.n_lances = n_lances

        self.securite = 2.5 + 3.0 * prudence / 100
        self.opposition_max = 0.6 + 1.6 * agressivite / 100
        self.pertes_max = 0.15 + 0.35 * agressivite / 100
        self.distance_reserve = 11.0
        self.ailes = []
        self.lances = []


    def organiser(self, vue: Vue, temps: float) -> None:
        archers = [u for u in vue.archers if u.equipe == self.equipe]
        cataphractaires = [u for u in vue.cataphractaires if u.equipe == self.equipe]
        depart = P.centre(archers + cataphractaires) or (0.0, 0.0)
        axe = P.angle(depart, P.centre(vue.ennemis) or depart)

        for i, unites in enumerate(self.decouper(archers, self.n_ailes, axe + math.pi / 2) if archers else []):
            nom = NOMS_AILES[i] if i < len(NOMS_AILES) else f"Aile {i + 1}"


            aile = self.nouveau_groupe(nom, unites, "ligne", 1.0, axe, role="aile", posture="harceler")
            aile.rayon_fuite = max(1.5, self.securite - 1.5)
            aile.point = None
            self.ailes.append(aile)

        n_lances = self.n_lances or (2 if len(cataphractaires) >= 12 else 1)
        for i, unites in enumerate(self.decouper(cataphractaires, n_lances, axe + math.pi / 2)
                                   if cataphractaires else []):
            lance = self.nouveau_groupe(f"Lance {i + 1}", unites, "coin", 0.9, axe, role="lance",
                                        posture="tenir")
            lance.etat, lance.depuis, lance.pv_depart, lance.pietine, lance.entree = RESERVE, temps, 0.0, None, None
            self.lances.append(lance)
        self.noter(temps, f"organisation : {len(self.ailes)} aile(s) d'archers, {len(self.lances)} lance(s)",
                   f"{len(archers)} archers montés, {len(cataphractaires)} cataphractaires")


    def reflechir(self, vue: Vue, temps: float) -> None:
        self.ailes = [g for g in self.ailes if self.effectif(g) > 0]
        self.lances = [g for g in self.lances if self.effectif(g) > 0]
        trebuchets = [u for u in vue.trebuchets if u.equipe != self.equipe]
        legionnaires = [u for u in vue.legionnaires if u.equipe != self.equipe]
        if not trebuchets:
            return
        siege = P.centre(trebuchets)
        groupes_romains = P.amas(legionnaires, 1.3)
        self._commander_ailes(vue, trebuchets, legionnaires, groupes_romains, siege, temps)
        for lance in self.lances:
            self._commander_lance(lance, vue, trebuchets, legionnaires, groupes_romains, siege, temps)


    def _commander_ailes(self, vue, trebuchets, legionnaires, groupes_romains, siege, temps) -> None:
        pris = []
        for aile in self.ailes:
            portee = next(u for u in aile.unites if u.vivant).portee
            cible = min(trebuchets, key=lambda t: (t.pv, P.distance(aile.centre(), (t.x, t.y))))
            meilleur, note_max = None, -math.inf
            for direction, point, degagement in P.ouvertures((cible.x, cible.y), portee - 1.0, legionnaires):
                if not self.carte.est_dans_la_carte(point[0], point[1], 0.5):
                    continue
                note = min(degagement, 9.0) - 0.04 * P.distance(aile.centre(), point)
                if any(P.ecart_angulaire(direction, autre) < math.radians(80) for autre in pris):
                    note -= 3.0
                if aile.point is not None and P.distance(aile.point, point) < 2.0:
                    note += 1.0
                if note > note_max:
                    meilleur, note_max = (direction, point, degagement), note
            if meilleur is not None and meilleur[2] >= self.securite:
                direction, point, degagement = meilleur
                pris.append(direction)
                aile.point = point
                self.diriger(aile, point[0], point[1], direction + math.pi)
                self.ordonner(temps, aile, "tire sur les trébuchets par une ouverture",
                              f"de ce côté, le légionnaire le plus proche est à {degagement:.0f} tuiles")
                continue

            aile.point = None
            if not groupes_romains:
                continue

            def interet(groupe):
                nus = sum(1 for u in groupe if u.armor_pierce <= STAT_ARMURE_LEGIONNAIRE)
                return nus - 0.05 * P.distance(aile.centre(), P.centre(groupe))
            groupe = max(groupes_romains, key=interet)
            centre = P.centre(groupe)
            nus = sum(1 for u in groupe if u.armor_pierce <= STAT_ARMURE_LEGIONNAIRE)
            point = P.vers(centre, P.vers(siege, centre, P.distance(siege, centre) + 10.0), portee - 1.0)
            self.diriger(aile, point[0], point[1], P.angle(point, centre))
            if nus:
                self.ordonner(temps, aile, "harcèle des légionnaires hors Shield Wall",
                              f"trébuchets couverts de tous côtés ; {nus} légionnaires vulnérables aux flèches")
            else:
                self.ordonner(temps, aile, "maintient la pression de l'extérieur",
                              "trébuchets couverts et légionnaires en Shield Wall : on les attire dehors")


    def _commander_lance(self, lance, vue, trebuchets, legionnaires, groupes_romains, siege, temps) -> None:
        centre = lance.centre()
        pv = sum(u.pv for u in lance.unites if u.vivant)
        effectif = self.effectif(lance)
        autour = len(P.a_moins_de(centre, legionnaires, 3.0))

        if lance.etat in (APPROCHE, ASSAUT):
            raison = None
            if lance.pv_depart > 0 and pv < lance.pv_depart * (1 - self.pertes_max):
                raison = f"plus de {self.pertes_max:.0%} de pertes dans cette charge"
            elif autour > self.opposition_max * effectif * 1.5:
                raison = f"{autour} légionnaires autour de {effectif} cataphractaires"
            elif lance.pietine is not None:
                vivants = [u for u in lance.pietine if u.vivant]
                if not vivants:
                    raison = "groupe visé détruit"
                elif (temps - lance.depuis > 4.0
                      and P.taux_shield_wall(vivants, STAT_ARMURE_LEGIONNAIRE) < 0.25):
                    raison = "ils ont ouvert les rangs : le piétinement ne paie plus, aux archers de jouer"
            if raison is not None:
                self._replier(lance, siege, legionnaires, temps, raison)
                return
            if lance.etat == APPROCHE:
                if P.distance(centre, lance.entree) < 2.5 or temps - lance.depuis > 20.0:
                    lance.etat = ASSAUT
                    lance.arreter()
                else:
                    self.diriger(lance, lance.entree[0], lance.entree[1])
            if lance.etat == ASSAUT:

                visees = trebuchets if lance.pietine is None else [u for u in lance.pietine if u.vivant]
                if visees:
                    lance.posture = "charger"
                    lance.cible = min(visees, key=lambda u: P.distance(centre, (u.x, u.y)))
            return

        if lance.etat == REPLI:
            if temps - lance.depuis < 6.0:
                return
            lance.etat = RESERVE


        meilleur, cout_min = None, math.inf
        for treb in trebuchets:
            for i in range(12):
                a = 2 * math.pi * i / 12
                entree = self.borner(treb.x + 9.0 * math.cos(a), treb.y + 9.0 * math.sin(a))
                barrage = len(P.dans_le_couloir(entree, (treb.x, treb.y), legionnaires, 0.95))
                soutien = len(P.dans_le_couloir(entree, (treb.x, treb.y), legionnaires, 3.0)) - barrage
                cout = 2.0 * barrage + soutien
                if cout + 0.03 * P.distance(centre, entree) < cout_min:
                    cout_min = cout + 0.03 * P.distance(centre, entree)
                    meilleur = (entree, barrage, soutien, cout, a)
        entree, barrage, soutien, cout, direction = meilleur
        a_pied_d_oeuvre = P.distance(centre, siege) <= self.distance_reserve + 5.0
        if a_pied_d_oeuvre and cout <= self.opposition_max * effectif:
            self._lancer(lance, temps, pv, entree, None)
            self.ordonner(temps, lance, "perce vers les trébuchets",
                          f"couloir peu gardé : {barrage} légionnaire(s) en travers, {soutien} à proximité")
            return


        proie = None
        for groupe in groupes_romains:
            if len(groupe) < 5 or P.taux_shield_wall(groupe, STAT_ARMURE_LEGIONNAIRE) < 0.5:
                continue
            if len(groupe) <= self.opposition_max * effectif * 1.5:
                if proie is None or P.distance(centre, P.centre(groupe)) < P.distance(centre, P.centre(proie)):
                    proie = groupe
        if proie is not None and a_pied_d_oeuvre:
            c = P.centre(proie)
            self._lancer(lance, temps, pv, P.vers(c, centre, 3.0), proie)
            self.ordonner(temps, lance, f"charge {len(proie)} légionnaires en rangs serrés",
                          "Shield Wall = cible idéale pour le piétinement ; s'ils s'ouvrent, les archers les usent")
            return

        attente = (siege[0] + self.distance_reserve * math.cos(direction),
                   siege[1] + self.distance_reserve * math.sin(direction))
        lance.posture = "tenir"
        self.diriger(lance, attente[0], attente[1], direction + math.pi)
        self.ordonner(temps, lance, "en réserve face au côté le moins défendu",
                      f"meilleur couloir encore trop gardé ({barrage} en travers, {soutien} à proximité)")

    def _lancer(self, lance, temps, pv, entree, proie) -> None:
        lance.etat, lance.depuis, lance.pv_depart = APPROCHE, temps, pv
        lance.entree, lance.pietine = self.borner(*entree), proie
        lance.posture = "tenir"
        self.diriger(lance, lance.entree[0], lance.entree[1])

    def _replier(self, lance, siege, legionnaires, temps, raison) -> None:
        direction, point, _ = max(P.ouvertures(siege, self.distance_reserve + 2.0, legionnaires, 12),
                                  key=lambda o: o[2] - 0.1 * P.distance(lance.centre(), o[1]))
        lance.etat, lance.depuis, lance.pietine = REPLI, temps, None
        lance.posture = "aucune"
        self.diriger(lance, point[0], point[1], direction + math.pi)
        self.ordonner(temps, lance, "décroche et se regroupe", raison)


    def ordres_individuels(self, vue: Vue, temps: float) -> list:
        chateau = vue.chateau
        if chateau is None or chateau.equipe != self.equipe or chateau.cooldown > 0:
            return []
        cibles = [e for e in vue.ennemis if a_portee(chateau, e)]
        if not cibles:
            return []

        def priorite(e):
            if e.type == TREBUCHET:
                return (0, e.pv)
            if e.type == LEGIONNAIRE and e.armor_pierce <= STAT_ARMURE_LEGIONNAIRE:
                return (1, e.pv)
            return (2, e.pv)
        return [(ATTAQUER, chateau.id, min(cibles, key=priorite).id)]


def surena_prudent(equipe: str = PARTHES, carte=None, logger=None) -> Surena:
    return Surena(equipe, agressivite=20, prudence=85, carte=carte, logger=logger)


def surena_agressif(equipe: str = PARTHES, carte=None, logger=None) -> Surena:
    return Surena(equipe, agressivite=90, prudence=25, carte=carte, logger=logger)
