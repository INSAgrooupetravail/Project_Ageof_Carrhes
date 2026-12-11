""" systeme global qui relie tout. 
moteur du jeu"""

''' --- A la cadence de la clock --- :
* Demander aux généraux de produire des ordres (appel à des fonctions de la classe IA)

* Récupérer les ordres des généraux IA
    liste de tuples retournée par l'appel a la fonction decider de la classe IA: 
    liste de : (id, nouvelle_position) ??? (avec nouvelle_position=(x, y) )

* Appliquer les ordres
    Mise à jour de liste_units en utilisant les fonctions de la classe unité.
    Les units attaquent automatiquement les ennemis à portée ???
    Gestion des dégats
    Gestion des buffs de formations
    -> Comment calculer les buffs, cerlce autour de chaque unité ?

* Gestion des bataillons/formations

 --- --- '''

import math
from moteur_de_jeu.Generation_systeme import Generation_systeme
from base_systeme.entite_systeme import *
from IA.generaux import *
from IA.crassus import *
from IA.surena import *

#def est_vivant(unite):
#   return unite.pv > 0

#def mettre_a_jour_unite(unite, delta, simu)
#   unite.update(delta, simu.unites)

#def mettre_a_jour_formation(formation, delta)
#   formation.update(delta)


class Simulation:
    def __init__(self):
        self.liste_units = []       # Liste qui contient les informations de manipulation de toutes les unités sur le terrain
        self.nb_iteration = 0       # Nombre de tours de la boucle principale depuis le début de la
        self.temps = 0.0            # temps écoulé depuis le début de la partie
        self.vainqueur = None
        self.gensys = Generation_systeme()  # produire le(s) scénario(s)
        self.crassus = Crassus()  # General des romains
        self.surena = Surena()   # General des


    def is_game_over_set_winner(self, units:list):
        # Condition : 3 trébuchets détruits ou chateau detruit
        # A IMPLEMENTER : S'il s'est passé plus de trois tours sans decision de la part des IA : match nul
        # cette fonction est appelée à chaque tour de boucle_simulation

        # Si l'attribut vainqueur est déjà set alors la partie est censée être terminée, on a déja un vainqueur
        if self.vainqueur is not None:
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
        # Retourne l'unité qui a l'id voulu
        # chercher l'unité
        for u in self.liste_units:
            if u.id == id:
                return u
        # Cas echec l'id cherché n'est pas présent dans la liste
        return None


    def deplacer_unite(self, id, new_x, new_y):
        # modifie les doordonnées d'une unité dans la liste_units
        u = self.chercher_unite( id )
        if u is not None:
            if u.vivant :
                u.x = new_x
                u.y = new_y



    def boucle_simulation(self, dt: float):
        '''
        Boucle de simulation. A appeler a chaque tick de clock dans prog.py
        Retourne le nom (string : "bleue" ou "rouge") de l'équipe vainqueure
        ou None tant qu'aucun vainqueur n'est désigné.
        '''

        # Si le nombre d'itérations est encore 0 alors il faut initialiser la liste d'unités.
        if self.nb_iteration == 0 :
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
        '''
        4 types d'ordres produits sous forme de tuples :
        - ("deplacer", unite_id, x, y)
        - ("attaquer", unite_id, cible_id)
        - ("arreter", unite_id)
        - ("changer_mode", unite_id)
        '''

        ordres_c = self.crassus.decider(self.liste_units, self.temps)
        ordres_s = self.surena.decider(self.liste_units, self.temps)

        # Appliquer les ordres :
        # A chaque fois que l'on applique des ordres ils faut les retirer des listes d'ordres
        # pour ne pas les executer deux fois.



        return self.vainqueur   # Doit logiquement être équivalent à "return None" si on
                                # arrive ici. Mais dans le doute autant return comme ça.
