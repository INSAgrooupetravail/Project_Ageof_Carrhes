import math
from base_systeme.donnees_entites import TYPE

LEGIONNAIRE = TYPE[1]
TREBUCHET = TYPE[2]

"""different type dordre"""
DEPLACER = "DEPLACER"
ARRETER = "ARRETER"
CHANGER_MODE = "CHANGER_MODE"

""" definition des espacement. calcul grace au donnees du sujet.
but avec legionnaire cest davoir un shieldwall donc avoir au moins 4 legionnaire a <= 0,42 mais sans se pietinner non plus
legio rayon = 0,2 et shieldwall cest un espacement de centre a centre <= a 0,42.
def aussi des formes possibles
"""
FORMES = ("bloc", "ligne", "colonne", "coin", "cercle")
ESPACEMENT_SERRE = 0.41 
RACINE3_SUR_2 = math.sqrt(3) / 2

"""permet la verification quon recoit bien un nombre correct et on le convertit en nombre a virgule
si probleme, on arrete le programme
"""
def nombre_fini(valeur):
    valeur = float(valeur)
    if not math.isfinite(valeur):
        raise ValueError("Une valeur finie est requise")
    return valeur

"""permet de centrer les positions autour dun point
on decale donc les places pour que le centre soit l ancre
"""
def centrer(places):
    if not places:
        return []
    mx = sum(x for x, _ in places) / len(places)
    my = sum(y for _, y in places) / len(places)
    return [(x - mx, y - my) for x, y in places]

"""a partir du nom dune forme, calculer_places permet de dessiner la forme
elle renvoie la liste de place avec des coordonnees locales autour de l ancre
"""
def calculer_places(forme, n, espacement):
    if forme not in FORMES:
        raise ValueError(f"Forme inconnue : {forme}")
    if n <= 0:
        return []
    if n == 1:
        return [(0.0, 0.0)]

    if forme == "cercle": """ calcul du rayon par rapport a la position des voisins"""
        rayon = espacement / (2 * math.sin(math.pi / n))
        return [(rayon * math.cos(2 * math.pi * i / n), rayon * math.sin(2 * math.pi * i / n))
                for i in range(n)]

    if forme == "coin":
        places = []
        rangee = 0
        while len(places) < n:
            nombre = min(rangee + 1, n - len(places))
            for i in range(nombre):
                places.append((-rangee * espacement * RACINE3_SUR_2, (i - rangee / 2) * espacement))
            rangee += 1
        return centrer(places)

    largeur = {"bloc": math.ceil(math.sqrt(n)), "ligne": math.ceil(n / 2), "colonne": min(2, n)}[forme]
    quinconce = forme != "colonne"
    places = []
    for i in range(n):
        rangee, colonne = divmod(i, largeur)
        decalage = 0.5 * (rangee % 2) if quinconce else 0.0
        profondeur = RACINE3_SUR_2 if quinconce else 1.0
        places.append((-rangee * espacement * profondeur, (colonne + decalage) * espacement))
    return centrer(places)

"""convertit les coordonnees locales quon a par rapport a l ancre pour les coordonnees globales de la carte
"""
def local_vers_monde(ax, ay, angle, avant, cote):
    c, s = math.cos(angle), math.sin(angle)
    return ax + avant * c - cote * s, ay + avant * s + cote * c


"""Creation de la class formation pour 
Gerer le placement, l orientation et le deplacement dun groupe
"""
class Formation:
    """init qui va initialiser le groupe avec des unnites vivantes
    faire en sorte davoir tout les attribut de base et apr defaut
    """
    def __init__(self, unites, forme="bloc", espacement=ESPACEMENT_SERRE, orientation=0.0):
        if forme not in FORMES:
            raise ValueError(f"Forme inconnue : {forme}")
        self.unites = []
        self.equipe = None
        for unite in unites:
            if unite.vivant:
                self._valider_unite(unite)
                self.unites.append(unite)
                self.equipe = unite.equipe
        self.forme = forme
        self.espacement = self._valider_espacement(espacement)
        self.orientation = nombre_fini(orientation)
        self.orientation_cible = self.orientation
        self.suivre_mouvement = True
        self.ancre_x, self.ancre_y = self.centre()
        self.destination = None
        self.places = {}
        self.erreur_cohesion = 0.0
        self._derniere_pos = {}          # id -> (x, y) au pas précédent
        self._bloque_depuis = {}         # id -> secondes sans avancer loin de sa place
        self._chrono = 0.0               # temps depuis la dernière redistribution des places
        self._recalculer_places()

    """verifie quune unite a le droit de rentrer dans la formation
    donc savoir si elle peut bouger
    si elle fait deja partie dun groupe
    de quel camp elle est 
    les donnees quelle a 
    """
    def _valider_unite(self, unite):
        if not callable(getattr(unite, "definir_destination", None)):
            raise ValueError("Une unité mobile est requise")
        if any(u.id == unite.id for u in self.unites):
            raise ValueError("Identifiant déjà présent")
        if self.unites and unite.equipe != self.equipe:
            raise ValueError("Les unités doivent être de la même équipe")
        for valeur in (unite.x, unite.y, unite.hitbox, unite.vitesse):
            nombre_fini(valeur)
        if unite.hitbox < 0 or unite.vitesse < 0:
            raise ValueError("Hitbox et vitesse doivent être positives ou nulles")

    """verifie l espacement demande est un nombre fini et positif donc pour etre utilisable
    """
    def _valider_espacement(self, valeur):
        valeur = nombre_fini(valeur)
        if valeur <= 0:
            raise ValueError("L'espacement doit être positif")
        return valeur

    """renvoie la position moyenne des unites pour trouver le centre
    donc sert pour l ancre
    """
    def centre(self):
        vivants = [u for u in self.unites if u.vivant]
        if not vivants:
            # Conserver l'ancre si le groupe est vide.
            return getattr(self, "ancre_x", 0.0), getattr(self, "ancre_y", 0.0)
        return (sum(u.x for u in vivants) / len(vivants), sum(u.y for u in vivants) / len(vivants))

    """garantit que l espacement utilise est assez grand pour que les unites ne se chevauchent pas 
    """
    def _espacement_effectif(self): 
        rayon = max((u.hitbox for u in self.unites), default=0.0)
        return max(self.espacement, 2 * rayon + 0.01)

    """donne la position sur la carte de ou doit se trouver l unite
    """ 
    def place_monde(self, unite):
        avant, cote = self.places[unite.id]
        return local_vers_monde(self.ancre_x, self.ancre_y, self.orientation, avant, cote)

    """recalcule les places et les attribue au unites
    donc nouvelle repartition des soldats
    """
    def _recalculer_places(self):
        locales = calculer_places(self.forme, len(self.unites), self._espacement_effectif())
        disponibles = list(range(len(locales)))
        self.places = {}
        unites = sorted(self.unites, key=lambda u: math.hypot(u.x - self.ancre_x, u.y - self.ancre_y),
                        reverse=True) """pour traiter les unites les plus eloignes de l ancre en premier"""
        monde = [local_vers_monde(self.ancre_x, self.ancre_y, self.orientation, avant, cote)
                 for avant, cote in locales]
        for unite in unites: """choix de la place libre la plus proche"""
            indice = min(disponibles,
                         key=lambda j: (unite.x - monde[j][0]) ** 2 + (unite.y - monde[j][1]) ** 2)
            self.places[unite.id] = locales[indice]
            disponibles.remove(indice)

    """donne la destination ou il faut aller a la formation
    """
    def avancer_vers(self, x, y):
        self.destination = (nombre_fini(x), nombre_fini(y))
        self.suivre_mouvement = True

    """arrete le deplacement de l ancre sans arreter el regroupement des troupes
    """
    def arreter(self):
        self.destination = None

    """fixe l orientation de la formation
    donc dans quelle direction elle doit aller
    """
    def orienter(self, angle):
        self.orientation_cible = nombre_fini(angle)
        self.suivre_mouvement = False

    """change la formation vers une autre forme
    possible changement despacement aussi
    """
    def changer_forme(self, forme, espacement=None):
        if forme not in FORMES:
            raise ValueError(f"Forme inconnue : {forme}")
        nouvel_espacement = self.espacement if espacement is None else self._valider_espacement(espacement)
        self.forme = forme
        self.espacement = nouvel_espacement
        self._recalculer_places()

    """fais rentrer une nouvelle unite dans la formation 
    renforts ou soldat egare
    """
    def ajouter_unite(self, unite):
        if not unite.vivant:
            return
        self._valider_unite(unite)
        self.unites.append(unite)
        self.equipe = unite.equipe
        self._recalculer_places()

    """fais sortir une unite de la formation et reorganise le groupe
    """
    def retirer_unite(self, unite):
        if unite not in self.unites:
            return []
        self.unites.remove(unite)
        if not self.unites:
            self.equipe = None
        self._recalculer_places()
        return [(ARRETER, unite.id)]

    def vitesse_max(self):
        """Calcule la vitesse du groupe avec une marge de rattrapage."""
        # Utiliser la vitesse de déplacement des trébuchets repliés.
        vitesses = [0.8 if u.type == TREBUCHET else u.vitesse for u in self.unites]
        return min(vitesses, default=0.0) * 0.92

    def _mettre_a_jour_orientation(self, dt):
        """Tourne progressivement vers l'orientation cible."""
        # Prendre le chemin angulaire le plus court.
        ecart = math.remainder(self.orientation_cible - self.orientation, 2 * math.pi)
        rayon = max(1.0, max((math.hypot(a, c) for a, c in self.places.values()), default=1.0))
        # Limiter la rotation selon la taille et la vitesse du groupe.
        pas = self.vitesse_max() * 0.9 / rayon * dt
        self.orientation += max(-pas, min(pas, ecart))

    def _ordres_trebuchet(self, unite, px, py):
        """Ordres pour un trébuchet : repli, déplacement ou déploiement."""
        if unite.changer_mode:
            return []                                  # déjà en train de (dé)plier : on attend

        # Replier avant le départ, même si l'unité est à sa place.
        if self.destination is not None and unite.mode == "immobile":
            return [(CHANGER_MODE, unite.id)]

        loin = math.hypot(unite.x - px, unite.y - py) > 0.3
        if loin:
            if unite.mode == "immobile":
                return [(CHANGER_MODE, unite.id)]      # se replier pour pouvoir bouger
            return [(DEPLACER, unite.id, px, py)]

        # Arrivé à sa place.
        ordres = [(ARRETER, unite.id)]
        if self.destination is None and unite.mode == "en-mouvement":
            ordres.append((CHANGER_MODE, unite.id))    # déployer seulement quand l'ancre est arrêtée
        return ordres

    def mettre_a_jour(self, dt):
        """Fait avancer l'ancre et renvoie la liste des ordres pour les unités du groupe.
        Ne modifie aucune unité : c'est le moteur qui applique les ordres."""
        dt = nombre_fini(dt)
        if dt < 0:
            raise ValueError("dt doit être positif ou nul")
        if dt == 0:
            return []

        # Réorganiser la formation après la perte d'une unité.
        vivants = [u for u in self.unites if u.vivant]
        if len(vivants) != len(self.unites):
            self.unites = vivants
            self._recalculer_places()
        if not self.unites:
            self.equipe = None
            return []

        # Mesurer l'écart moyen entre les unités et leurs places.
        distances = [math.hypot(u.x - self.place_monde(u)[0], u.y - self.place_monde(u)[1])
                     for u in self.unites]
        self.erreur_cohesion = sum(distances) / len(distances)

        # Ralentir sans attendre un placement parfait de toutes les unités.
        frein = 1.0 if self.erreur_cohesion <= 0.35 else max(0.15, 1 - (self.erreur_cohesion - 0.35) / 1.6)

        # Attendre le repli des trébuchets avant de déplacer l'ancre.
        siege_indisponible = any(u.type == TREBUCHET and (u.changer_mode or u.mode != "en-mouvement")
                                 for u in self.unites)

        if self.destination is not None:
            tx, ty = self.destination
            dx, dy = tx - self.ancre_x, ty - self.ancre_y
            distance = math.hypot(dx, dy)
            if self.suivre_mouvement and distance > 1e-9:
                self.orientation_cible = math.atan2(dy, dx)
            if not siege_indisponible:
                # Limiter le déplacement pour ne pas dépasser la destination.
                pas = min(distance, self.vitesse_max() * frein * dt)
                if distance > 1e-9:
                    self.ancre_x += dx / distance * pas
                    self.ancre_y += dy / distance * pas
                if distance <= pas:
                    self.destination = None

        self._mettre_a_jour_orientation(dt)

        # Blocages : on mesure, et on redistribue les places si besoin.
        self._mesurer_blocages(dt)
        self._redistribuer(dt)

        # Un ordre (ou deux pour un trébuchet) par unité.
        ordres = []
        for unite in self.unites:
            px, py = self.place_monde(unite)
            if unite.type == TREBUCHET:
                ordres.extend(self._ordres_trebuchet(unite, px, py))
            elif self._bloque_depuis.get(unite.id, 0.0) > 2.0:
                ordres.append(self._pas_de_cote(unite, px, py))
            else:
                ordres.append((DEPLACER, unite.id, px, py))
        return ordres

    # ------------------------------------------------------------ blocages
    def _mesurer_blocages(self, dt):
        """Compte depuis combien de temps chaque unité, loin de sa place, ne bouge plus."""
        for u in self.unites:
            px, py = self.place_monde(u)
            ancienne = self._derniere_pos.get(u.id, (u.x, u.y))
            immobile = math.hypot(u.x - ancienne[0], u.y - ancienne[1]) <= 0.01
            loin = math.hypot(u.x - px, u.y - py) > 0.15
            if loin and immobile and u.cooldown_animation == 0:
                self._bloque_depuis[u.id] = self._bloque_depuis.get(u.id, 0.0) + dt
            else:
                self._bloque_depuis[u.id] = 0.0
            self._derniere_pos[u.id] = (u.x, u.y)

    def _redistribuer(self, dt):
        """Toutes les secondes, si des unités sont loin de leur place, redistribue les MÊMES
        places selon les positions actuelles, puis échange deux à deux tant que la somme des
        distances au carré diminue (un voisin glisse dans le trou, l'unité restée dehors
        prend sa place). Ne touche qu'à l'état interne de la formation."""
        self._chrono += dt
        if self._chrono < 1.0 or self.erreur_cohesion < 0.05:
            return
        self._chrono = 0.0
        locales = list(self.places.values())
        monde = [local_vers_monde(self.ancre_x, self.ancre_y, self.orientation, a, c) for a, c in locales]

        def cout(i, j):
            u = self.unites[i]
            return (u.x - monde[j][0]) ** 2 + (u.y - monde[j][1]) ** 2

        paires = sorted((cout(i, j), i, j) for i in range(len(self.unites)) for j in range(len(monde)))
        choix, prises_u, prises_p = {}, set(), set()
        for _, i, j in paires:                         # la paire unité/place la plus proche d'abord
            if i not in prises_u and j not in prises_p:
                choix[i] = j
                prises_u.add(i)
                prises_p.add(j)
        ameliore = True
        while ameliore:
            ameliore = False
            for a in choix:
                for b in choix:
                    if a < b and cout(a, choix[b]) + cout(b, choix[a]) < cout(a, choix[a]) + cout(b, choix[b]) - 1e-6:
                        choix[a], choix[b] = choix[b], choix[a]
                        ameliore = True
        self.places = {self.unites[i].id: locales[j] for i, j in choix.items()}

    def _pas_de_cote(self, u, px, py):
        """Ordre de contournement : un pas à 45° de la route, à gauche ou à droite selon l'unité."""
        dx, dy = px - u.x, py - u.y
        d = math.hypot(dx, dy) or 1.0
        sens = 1 if u.id % 2 == 0 else -1
        c, s = math.cos(sens * math.pi / 4), math.sin(sens * math.pi / 4)
        return (DEPLACER, u.id, u.x + (dx * c - dy * s) / d * 0.8, u.y + (dx * s + dy * c) / d * 0.8)

    def est_arrivee(self, tolerance=0.3):
        """Vérifie que l'ancre est arrêtée et les unités à leurs places."""
        tolerance = nombre_fini(tolerance)
        if tolerance < 0:
            raise ValueError("La tolérance doit être positive ou nulle")
        return self.destination is None and all(
            math.hypot(u.x - self.place_monde(u)[0], u.y - self.place_monde(u)[1]) <= tolerance
            for u in self.unites)