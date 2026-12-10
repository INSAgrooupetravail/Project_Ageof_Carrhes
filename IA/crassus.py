import math

from IA import perception as P
from IA.generaux import (GeneralTactique, Vue, ROMAINS, ATTAQUER, ARRETER, CHANGER_MODE,
                         DEPLOYE, REPLIE, a_portee)

POSTE, ECRAN, CHASSE = "poste", "écran", "chasse"
CHIFFRES = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X"]

ESPACEMENT_OUVERT = 0.86

ESPACEMENT_CONVOI = 1.3


class Crassus(GeneralTactique):
    nom = "CRASSUS"

    def __init__(self, equipe: str = ROMAINS, agressivite: float = 50, prudence: float = 50,
                 taille_cohorte: int = 11, part_garde: float = 0.25,
                 duree_min_posture: float = 3.0):
        super().__init__(equipe)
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
        from formation.formation import ESPACEMENT_SERRE
        self.esp_serre, self.esp_ouvert = ESPACEMENT_SERRE, ESPACEMENT_OUVERT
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
            self.point_tir = P.vers(cible, centre, distance_tir)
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
        # ------------------------------------------------------------------ réflexion
    def reflechir(self, vue: Vue, temps: float) -> None:
        cataphractaires = [e for e in vue.cataphractaires if e.equipe != self.equipe]
        archers = [e for e in vue.archers if e.equipe != self.equipe]
        chateau = vue.chateau

        # 1. Le convoi de trébuchets marche vers le point de tir.
        if self.convoi is not None and self.effectif(self.convoi) and self.point_tir:
            self.diriger(self.convoi, *self.point_tir)
            centre = (self.convoi.ancre_x, self.convoi.ancre_y)
            self.phase = "tir" if self.convoi.destination is None else "marche"
            self.ordonner(temps, self.convoi, "marcher vers le point de tir" if self.phase == "marche"
                          else "déployer et tirer", "objectif : détruire le château")
        else:
            centre = P.centre([u for u in vue.legionnaires if u.equipe == self.equipe]) or (0.0, 0.0)
        axe = P.angle(centre, (chateau.x, chateau.y)) if chateau else 0.0

        # 2. La garde reste collée au convoi.
        if self.garde is not None and self.effectif(self.garde):
            self.diriger(self.garde, centre[0], centre[1], face=axe)
            self.ordonner(temps, self.garde, "escorter le convoi", "protéger les trébuchets au plus près")

        # 3. Les cohortes forment un écran du côté de la menace.
        cohortes = [c for c in self.cohortes if self.effectif(c)]
        if not cohortes:
            return
        mobiles = cataphractaires + archers
        proches = [e for e in mobiles if P.distance((e.x, e.y), centre) <= self.rayon_ecran]
        cible_menace = P.centre(proches) or P.centre(mobiles)
        direction = P.angle(centre, cible_menace) if cible_menace else axe

        # Quelques cohortes chassent les archers trop proches (sans dépasser la laisse).
        archers_proches = [a for a in archers if P.distance((a.x, a.y), centre) <= self.rayon_ecran]
        n_chasse = 0
        if len(cohortes) >= 3 and archers_proches:
            n_chasse = min(len(cohortes) - 2, round(len(archers_proches) / self.archers_par_cohorte))
        centre_archers = P.centre(archers_proches)
        if n_chasse and centre_archers:
            chasseurs = sorted(cohortes, key=lambda c: P.distance((c.ancre_x, c.ancre_y), centre_archers))[:n_chasse]
        else:
            chasseurs = []

        # Places de l'écran : menaces de plusieurs côtés -> tout autour ; sinon arc de 120° face à la menace.
        ecran = [c for c in cohortes if c not in chasseurs]
        n = len(ecran)
        cotes = {round(P.angle(centre, (e.x, e.y)) / (math.pi / 2)) % 4 for e in proches}
        ouverture = 2 * math.pi * (n - 1) / n if (len(cotes) >= 2 or archers_proches) else math.radians(120)
        angles = [direction + ouverture * ((i - (n - 1) / 2) / max(1, n - 1)) for i in range(n)]
        ecran.sort(key=lambda c: math.remainder(P.angle(centre, (c.ancre_x, c.ancre_y)) - direction, 2 * math.pi))
        for cohorte, a in zip(ecran, angles):
            if cohorte.etat != POSTE and temps - cohorte.depuis_mission < self.duree_min_mission:
                continue
            cohorte.etat = POSTE
            x, y = centre[0] + self.rayon_poste * math.cos(a), centre[1] + self.rayon_poste * math.sin(a)
            self.diriger(cohorte, x, y, face=a)
            self.ordonner(temps, cohorte, "tenir l'écran", "bloquer la route vers les trébuchets")
        for cohorte in chasseurs:
            if cohorte.etat != CHASSE:
                cohorte.etat, cohorte.depuis_mission = CHASSE, temps
            point = centre_archers
            if P.distance(point, centre) > self.laisse:
                point = P.vers(centre, point, self.laisse)
            self.diriger(cohorte, *point)
            self.ordonner(temps, cohorte, "chasser les archers", "les archers sont à portée des trébuchets")

        # 4. Densité : écarté contre les cataphractaires, serré contre les flèches.
        for cohorte in cohortes:
            c = (cohorte.ancre_x, cohorte.ancre_y)
            charge = any(P.distance((e.x, e.y), c) <= self.rayon_ouverture for e in cataphractaires)
            fleches = any(P.distance((e.x, e.y), c) <= 9.0 for e in archers)
            voulu = self.esp_ouvert if charge else (self.esp_serre if fleches else cohorte.espacement)
            if abs(voulu - cohorte.espacement) > 0.01 and temps - cohorte.depuis_posture >= self.duree_min_posture:
                cohorte.depuis_posture = temps
                if voulu == self.esp_ouvert:
                    cohorte.espacer(voulu)
                    self.ordonner(temps, cohorte, "s'écarter", "cataphractaires proches : éviter le piétinement")
                else:
                    cohorte.resserrer()
                    self.ordonner(temps, cohorte, "se serrer", "archers à portée : shield wall")
            # Toujours prêtes à frapper ce qui s'approche de leur place.
            cohorte.posture = "engager"
            cohorte.laisse = 4.0 if cohorte.etat == CHASSE else 3.0

    def ordres_individuels(self, vue: Vue, temps: float) -> list:
        """Les trébuchets déployés tirent sur le château dès qu'ils le peuvent."""
        ordres = []
        chateau = vue.chateau
        if chateau is None:
            return ordres
        for t in vue.trebuchets:
            if (t.equipe == self.equipe and t.mode == DEPLOYE and not t.changer_mode
                    and t.cooldown <= 0 and t.cooldown_animation <= 0 and a_portee(t, chateau)):
                ordres.append((ATTAQUER, t.id, chateau.id))
        return ordres