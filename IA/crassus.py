import math

from IA import perception as P
from IA.generaux import (GeneralTactique, Vue, ROMAINS, ATTAQUER, ARRETER, CHANGER_MODE,
                         DEPLOYE, REPLIE, a_portee, module_formation, normaliser)

POSTE, ECRAN, CHASSE = "poste", "écran", "chasse"
CHIFFRES = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

ESPACEMENT_OUVERT = 0.86

ESPACEMENT_CONVOI = 1.3


class Crassus(GeneralTactique):
    nom = "CRASSUS"

    def __init__(self, equipe: str = ROMAINS, agressivite: float = 50, prudence: float = 50,
                 taille_cohorte: int = 11, part_garde: float = 0.25,
                 duree_min_posture: float = 3.0, carte=None, logger=None):
        super().__init__(equipe, carte, logger)
        self.agressivite = agressivite
        self.prudence = prudence
        self.taille_cohorte = taille_cohorte
        self.part_garde = part_garde
        self.duree_min_posture = duree_min_posture
        self.duree_min_mission = 2.5

        self.laisse = 5.0 + 8.0 * agressivite / 100
        self.anticipation = 0.5 + 2.0 * agressivite / 100

        self.archers_par_cohorte = 20 - 15 * agressivite / 100
        self.sortie = 2.0 + 3.0 * agressivite / 100
        self.rayon_ouverture = 4.0 + 5.0 * prudence / 100
        self.rayon_ecran = 10.0 + 10.0 * prudence / 100
        self.rayon_poste = 5.5
        self.garde = None
        self.cohortes = []
        self.convoi = None

        self.point_tir = None
        self.phase = ""


    def organiser(self, vue: Vue, temps: float) -> None:
        self.esp_serre = module_formation().ESPACEMENT_SERRE
        self.esp_ouvert = ESPACEMENT_OUVERT
        legionnaires = [u for u in vue.legionnaires if u.equipe == self.equipe]
        trebuchets = [u for u in vue.trebuchets if u.equipe == self.equipe]
        chateau = vue.chateau
        centre = P.centre(trebuchets) or P.centre(legionnaires) or (0.0, 0.0)
        cible = (chateau.x, chateau.y) if chateau else centre
        axe = P.angle(centre, cible)


        self._rayon_amas = 0.0
        if trebuchets and chateau:
            portee = min(u.portee for u in trebuchets)
            distance_tir = max(portee - 1.5, min(portee - 0.3, chateau.portee + 2.0))
            self.point_tir = self.borner(*P.vers(cible, centre, distance_tir))
            n = len(trebuchets)
            self._rayon_amas = 0.0 if n == 1 else ESPACEMENT_CONVOI / (2 * math.sin(math.pi / n))
            self.convoi = self.nouveau_groupe("Convoi", trebuchets, "cercle", ESPACEMENT_CONVOI, axe,
                                              role="convoi", posture="aucune")


        self._rayon_garde = self._rayon_amas + 1.6
        n_garde = 0
        if trebuchets and len(legionnaires) >= 6:
            pour_fermer = math.ceil(2 * math.pi * self._rayon_garde / self.esp_ouvert)
            n_garde = max(round(self.part_garde * len(legionnaires)), pour_fermer)
            n_garde = min(n_garde, len(legionnaires) // 2)
        par_distance = sorted(legionnaires, key=lambda u: P.distance((u.x, u.y), centre))
        if n_garde:
            self.garde = self.nouveau_groupe("Garde", par_distance[:n_garde], "cercle",
                                             self.esp_ouvert, axe, role="garde")
            self.garde.posture, self.garde.laisse = "engager", 1.0
        reste = par_distance[n_garde:]
        if reste:
            n_cohortes = max(1, round(len(reste) / max(1, self.taille_cohorte)))
            for i, unites in enumerate(self.decouper(reste, n_cohortes, axe + math.pi / 2)):
                nom = "Cohorte " + (CHIFFRES[i] if i < len(CHIFFRES) else str(i + 1))
                cohorte = self.nouveau_groupe(nom, unites, "ligne", self.esp_serre, axe, role="cohorte")
                cohorte.etat, cohorte.vise, cohorte.depuis_posture = POSTE, None, -1e9
                cohorte.depuis_mission = -1e9
                self.cohortes.append(cohorte)
        self.noter(temps, f"organisation : garde de {n_garde}, {len(self.cohortes)} cohorte(s)",
                   f"{len(legionnaires)} légionnaires pour {len(trebuchets)} trébuchet(s)")


    def reflechir(self, vue: Vue, temps: float) -> None:
        self.cohortes = [c for c in self.cohortes if self.effectif(c) > 0]
        trebuchets = [u for u in vue.trebuchets if u.equipe == self.equipe]
        miens = [u for u in vue.legionnaires if u.equipe == self.equipe]
        if self.convoi is not None and self.effectif(self.convoi) > 0 and self.point_tir is not None:
            self.diriger(self.convoi, self.point_tir[0], self.point_tir[1])
            siege = (self.convoi.ancre_x, self.convoi.ancre_y)
        else:
            siege = P.centre(trebuchets) or P.centre(miens)
        if siege is None:
            return
        chateau = vue.chateau
        cataphractaires = [u for u in vue.cataphractaires if u.equipe != self.equipe]
        archers = [u for u in vue.archers if u.equipe != self.equipe]
        cavalerie = cataphractaires + archers
        front = P.angle(siege, P.centre(cavalerie) or ((chateau.x, chateau.y) if chateau else siege))

        self._suivre_phase(trebuchets, temps)
        self._commander_garde(siege, trebuchets, temps)
        missions = self._attribuer_missions(siege, trebuchets, cataphractaires, archers, temps)

        libres = [c for c in self.cohortes if c not in missions]
        ecart = 2 * math.pi / max(1, len(self.cohortes))
        postes = [front + (i - (len(libres) - 1) / 2) * ecart for i in range(len(libres))]
        libres.sort(key=lambda c: math.remainder(P.angle(siege, c.centre()) - front, 2 * math.pi))

        for cohorte in self.cohortes:
            if cohorte in missions:
                genre, centre_menace, nombre = missions[cohorte]
                d = P.distance(siege, centre_menace)
                direction = P.angle(siege, centre_menace)
                if genre == ECRAN:
                    recul = min(self.rayon_poste, max(self._rayon_garde + 1.5, d - 2.0))
                    point = P.vers(siege, centre_menace, recul)
                    point = self._hors_portee_chateau(point, chateau)
                    self.diriger(cohorte, point[0], point[1], direction)
                    self.ordonner(temps, cohorte, "écran face aux cataphractaires",
                                  f"{nombre} cataphractaires à {d:.0f} tuiles des trébuchets : on barre leur route")
                else:
                    avance = max(self._rayon_garde + 1.5, min(d - 1.0, self.laisse - self.sortie))
                    point = P.vers(siege, centre_menace, avance)
                    self.diriger(cohorte, point[0], point[1], direction)
                    self.ordonner(temps, cohorte, "chasse les archers",
                                  f"{nombre} archers approchent à {d:.0f} tuiles des trébuchets : on va "
                                  f"à leur rencontre avant qu'ils tirent (laisse de {self.laisse:.0f} tuiles)")
                cohorte.etat, cohorte.vise = genre, centre_menace
            else:
                direction = postes[libres.index(cohorte)]
                point = (siege[0] + self.rayon_poste * math.cos(direction),
                         siege[1] + self.rayon_poste * math.sin(direction))
                point = self._hors_portee_chateau(point, chateau)
                self.diriger(cohorte, point[0], point[1], direction)
                self.ordonner(temps, cohorte, "au poste autour des trébuchets",
                              "aucune menace à traiter : on couvre le convoi côté ennemi")
                cohorte.etat, cohorte.vise = POSTE, None


            eloignement = P.distance((cohorte.ancre_x, cohorte.ancre_y), siege)
            cohorte.posture = "engager"
            cohorte.laisse = max(1.0, min(self.sortie, self.laisse - eloignement))
            self._regler_densite(cohorte, cataphractaires, temps)

    def _suivre_phase(self, trebuchets: list, temps: float) -> None:
        if not trebuchets:
            phase, raison = "plus de trébuchets", "le siège est perdu"
        elif all(t.mode == DEPLOYE and not t.changer_mode for t in trebuchets) and self._en_position():
            phase, raison = "siège : les trébuchets tirent sur le château", "tous en position de tir"
        elif self._en_position():
            phase, raison = "mise en batterie", "les trébuchets arrivent à distance de tir"
        elif all(t.mode == DEPLOYE or t.changer_mode for t in trebuchets):
            phase, raison = "rassemblement : repli des trébuchets", "ils doivent être repliés pour marcher"
        else:
            phase, raison = "marche vers la position de tir", "le château n'est pas encore à portée"
        if phase != self.phase:
            self.phase = phase
            self.noter(temps, phase, raison)

    def _en_position(self) -> bool:
        if self.convoi is None or self.effectif(self.convoi) == 0:
            return True
        return self.convoi.destination is None

    def _commander_garde(self, siege, trebuchets, temps: float) -> None:
        garde = self.garde
        if garde is None or self.effectif(garde) == 0:
            return

        rayon = max(self._rayon_garde, self.effectif(garde) * 0.8 / (2 * math.pi))
        eloignement = max((P.distance(siege, (t.x, t.y)) for t in trebuchets), default=0.0)
        rayon = max(rayon, min(eloignement + 1.2, 8.0))
        self.encercler(garde, siege[0], siege[1], rayon)
        self.ordonner(temps, garde, "cercle autour des trébuchets",
                      "aucun cheval ne doit pouvoir atteindre les trébuchets")

    def _attribuer_missions(self, siege, trebuchets, cataphractaires, archers, temps) -> dict:
        menaces = []
        for groupe in P.amas(cataphractaires, 3.0):
            c = P.centre(groupe)
            d = P.distance(c, siege)
            if d <= self.rayon_ecran:
                delai = max(0.0, d - self._rayon_garde) / max(0.1, groupe[0].vitesse) + 5.0
                menaces.append([delai, ECRAN, c, len(groupe), 1])
        for groupe in P.amas(archers, 3.5):
            c = P.centre(groupe)
            portee = groupe[0].portee
            d_treb = min((u.distance_avec(t) for u in groupe for t in trebuchets),
                         default=math.inf)
            delai = max(0.0, d_treb - portee) / max(0.1, groupe[0].vitesse)
            if delai <= self.anticipation:
                menaces.append([delai, CHASSE, c, len(groupe), math.ceil(len(groupe) / self.archers_par_cohorte)])
        menaces.sort(key=lambda m: m[0])

        max_chasseurs = max(1, round(len(self.cohortes) * (0.34 + 0.66 * self.agressivite / 100)))
        missions, chasseurs = {}, 0
        encore = True
        while encore:
            encore = False
            for menace in menaces:
                _, genre, c, nombre, voulues = menace
                candidates = [k for k in self.cohortes if k not in missions]
                if not candidates:
                    break
                if voulues <= 0 or (genre == CHASSE and chasseurs >= max_chasseurs):
                    continue

                def cout(k):
                    d = P.distance(k.centre(), c)
                    if k.etat == genre and k.vise is not None and P.distance(k.vise, c) < 4.0:
                        d -= 3.0
                    return d
                choisie = min(candidates, key=cout)
                missions[choisie] = (genre, c, nombre)
                choisie.depuis_mission = temps
                chasseurs += genre == CHASSE
                menace[4] -= 1
                encore = True

        for k in self.cohortes:
            if k not in missions and k.etat != POSTE and k.vise is not None and temps - k.depuis_mission < self.duree_min_mission:
                missions[k] = (k.etat, k.vise, 0)
        return missions

    def _regler_densite(self, cohorte, cataphractaires, temps: float) -> None:
        c = cohorte.centre()
        d = min((P.distance(c, (u.x, u.y)) for u in cataphractaires), default=math.inf)
        serre = cohorte.espacement <= self.esp_serre + 1e-6
        seuil = self.rayon_ouverture + (2.0 if not serre else 0.0)
        ouvrir = d < seuil
        if ouvrir == (not serre):
            return
        if temps - cohorte.depuis_posture < (1.0 if ouvrir else self.duree_min_posture):
            return
        cohorte.depuis_posture = temps
        if ouvrir:
            cohorte.changer_forme(cohorte.forme, self.esp_ouvert)
            self.consigner(temps, cohorte.nom, "ouvre les rangs",
                           f"cataphractaires à {d:.0f} tuiles : on limite le piétinement "
                           f"et on élargit le barrage")
        else:
            cohorte.changer_forme(cohorte.forme, self.esp_serre)
            self.consigner(temps, cohorte.nom, "serre les rangs (Shield Wall)",
                           "plus de cataphractaires à proximité : on se protège des flèches")

    def _hors_portee_chateau(self, point, chateau):
        if chateau is None:
            return point
        return P.borner_hors_du_cercle(point, (chateau.x, chateau.y), chateau.portee + 0.8)


    def ordres_individuels(self, vue: Vue, temps: float) -> list:
        ordres = []
        chateau = vue.chateau
        if chateau is None:
            return ordres
        for treb in vue.trebuchets:
            if treb.equipe != self.equipe or treb.changer_mode:
                continue
            dans_convoi = self.convoi is not None and treb in self.convoi.unites
            if (dans_convoi and treb.mode == REPLIE and self.bloque_depuis(treb, temps) > 3.0
                    and a_portee(treb, chateau) and treb.distance_avec(chateau) > chateau.portee + 0.5):
                ordres += normaliser(self.convoi.retirer_unite(treb))
                dans_convoi = False
                self.noter(temps, "se déploie sur place",
                           "bloqué en chemin, mais le château est déjà à portée", cible=str(treb.id))
            if treb.mode == DEPLOYE:
                if a_portee(treb, chateau):
                    ordres.append((ATTAQUER, treb.id, chateau.id))
            elif not dans_convoi:
                ordres += [(ARRETER, treb.id), (CHANGER_MODE, treb.id)]
        return ordres


def crassus_defensif(equipe: str = ROMAINS, carte=None, logger=None) -> Crassus:
    return Crassus(equipe, agressivite=15, prudence=85, part_garde=0.35, carte=carte, logger=logger)


def crassus_agressif(equipe: str = ROMAINS, carte=None, logger=None) -> Crassus:
    return Crassus(equipe, agressivite=90, prudence=30, part_garde=0.2, carte=carte, logger=logger)
