""" systeme global qui relie tout. 
moteur du jeu"""
from time import sleep

''' --- A la cadence de la clock --- :
* Demander aux généraux de produire des ordres (appel à des fonctions de la classe IA)

* Récupérer les ordres des généraux IA

* Appliquer les ordres
    Mise à jour de liste_units en utilisant les fonctions de la classe unité.
    Les units attaquent automatiquement les ennemis à portée ???
    Gestion des dégats
    Gestion des buffs de formations
    -> Comment calculer les buffs, cerlce autour de chaque unité ?

* Gestion des bataillons/formations

 --- --- '''

from moteur_de_jeu.Generation_systeme import Generation_systeme
from IA.generaux import *
from IA.crassus import *
from IA.surena import *
from base_systeme.map_systeme import *

#def est_vivant(unite):
#   return unite.pv > 0

#def mettre_a_jour_unite(unite, delta, simu)
#   unite.update(delta, simu.unites)

#def mettre_a_jour_formation(formation, delta)
#   formation.update(delta)


class Simulation:
    def __init__(self):
        self.liste_units = []       # Liste qui contient les informations de manipulation de toutes les unités sur le terrain
        self.nb_iteration = 0       # Nombre de tours de la boucle principale depuis le début de la partie
        self.nb_sans_ordres = 0
        self.temps = 0.0            # temps écoulé depuis le début de la partie
        self.vainqueur = None
        self.gensys = Generation_systeme()  # produire le(s) scénario(s)
        self.crassus = Crassus()  # General des romains
        self.surena = Surena()   # General des
        self.map = map()        # Carte qui représente l'espace de simulation


    def is_game_over_set_winner(self, units:list):
        """ Cette fonction vérifie si une des conditions de victoire est validée.
        Conditions : 3 trébuchets détruits ou chateau détruit.
        Cette fonction est appelée à chaque tour de boucle_simulation"""

        # Si l'attribut vainqueur est déjà set alors la partie est censée être terminée, on a déja un vainqueur
        if self.vainqueur is not None:
            return True

        if self.nb_sans_ordres > 3:
            self.vainqueur = "égalité"
            return True

        for unit in units:
            if unit.type == "chateau" and not unit.vivant:  # Si chateau détruit les rouge gagnent
                self.vainqueur = "rouge"
                return True

            if all(not unit.vivant for unit in units if unit.type == "trebuchet"):    # Si tous les trébuchets sont morts les bleus gagnent
                self.vainqueur = "bleue"
                return True

        return False


    def chercher_unite(self, id):
        """ Retourne l'unité qui a l'id voulu """
        # chercher l'unité
        for u in self.liste_units:
            if u.id == id:
                return u
        # Cas echec l'id cherché n'est pas présent dans la liste


    def deplacer_unite(self, id, new_x, new_y):
        """ Modifie les coordonnées d'une unité dans la liste_units """
        u = self.chercher_unite( id )
        if u is not None:
            if u.vivant :
                u.x = new_x
                u.y = new_y


    def appliquer_ordres(self, ordres: list):
        """ Prend une liste d'ordres sous forme de tuples en paramètre et les applique.
         Quatre types d'ordres (tuples) :
         - ("DEPLACER", unite_id, x, y)
         - ("ATTAQUER", unite_id, cible_id)
         - ("ARRETER", unite_id)
         - ("CHANGER_MODE", unite_id) """

        if ordres is None or len(ordres) == 0:
            return

        # Tant que la liste de tuples (ordre) n'est pas vide on regarde le prochain ordre
        while ordres:
            ordre = ordres.pop(0)   # pop(0) retire et retourne le premier element de la liste
            if ordre is None :
                continue

            action = ordre[0]
            unit = self.chercher_unite(ordre[1])
            if unit is None:
                continue

            if action == DEPLACER:
                unit.definir_destination( ordre[2], ordre[3] )

            elif action == ATTAQUER:
                cible_id = ordre[2]
                cible = self.chercher_unite(cible_id)
                if cible is not None:
                    unit.cible_en_cours = cible
                    if unit.type == "cataphractaire":
                        if unit.peut_attaquer(cible):
                            unit.attaquer(cible, self.liste_units)
                    else:
                        if unit.peut_attaquer(cible):
                            unit.attaquer(cible)

            elif action == ARRETER:
                unit.cible_en_cours = None

            elif action == CHANGER_MODE:
                unit.actualiser_mode(self.temps)



    def init_scenar(self):
        self.gensys.charger_scenario(liste=self.liste_units)


    def boucle_simulation(self, dt: float):
        """
        Boucle de simulation. A appeler a chaque tick de clock dans prog.py
        Retourne le nom (string : "bleue" ou "rouge") de l'équipe vainqueure
        ou None tant qu'aucun vainqueur n'est désigné.
        """

        # Si le nombre d'itérations est encore 0 alors il faut initialiser la liste d'unités.
        if self.nb_iteration == -1 :
            self.gensys.charger_scenario(liste = self.liste_units)

        # Vérifions si dans l'état actuel (mis en place par l'init ou tour précédent)
        # permet de désigner un vainqueur :
        if self.is_game_over_set_winner(units=self.liste_units):
            return self.vainqueur

        # Incrémenter le temps écoulé de dt (temps écoulé depuis dernier appel à cette fonction)
        self.temps += dt
        # Incrémenter le nombre de tours de boucle depuis le début de la partie.
        self.nb_iteration += 1

        # Demander aux IA de produire des ordres pour ce tour :
        ordres_c = self.crassus.decider(self.liste_units, self.temps)
        ordres_s = self.surena.decider(self.liste_units, self.temps)

        # Si les deux listes sont vides alors c'est que les deux IA ne font rien
        # Dans ce cas incrémenter la variable pour vérifier l'égalité
        # Sinon si on avait déjà incrémenté la variable,
        # mais que maintenant l'IA joue alors on remet à zéro.
        if not ordres_c and not ordres_s:
            self.nb_sans_ordres += 1
            return None
        elif self.nb_sans_ordres != 0:
            self.nb_sans_ordres = 0

        # Appliquer les ordres :
        self.appliquer_ordres(ordres_c)
        self.appliquer_ordres(ordres_s)

        # Effectuer les déplacements sur toutes les unités (mise a jour des positions) :
        for u in self.liste_units:
            if u.type != "chateau":
                u.avancer(self.temps, self.liste_units, self.map)




        return self.vainqueur   # Doit logiquement être équivalent à "return None" si on
                                # arrive ici. Mais dans le doute autant return comme ça.
