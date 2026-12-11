from __future__ import annotations
import math
import random
from base_systeme.map_systeme import map
from base_systeme.donnees_entites import *
from base_systeme.gestion_erreur import raport_erreur
class Entite:
    def __init__(self, id,x:float,y:float,type:str,equipe:str):
        self.id = id
        self.type:str = type
        self.equipe:str=equipe
        self.x:float=x
        self.y:float=y
        self.vivant:bool=True
        self.pv_max:float=PV_MAX[type]#utile si on veut savoir quel est le pourcentage de la santé de l'Unite
        self.pv:float=PV_MAX[type]
        self.armor_melee:float=STAT_ARMURE_PROXIMITE[type]
        self.armor_pierce:float=STAT_ARMURE_DISTANCE[type]
        self.attack_base:float=STAT_ATTAQUE[type]
        self.attack_type:str=TYPE_ATTAQUE[type]
        self.portee_min:float=STAT_PORTEE_MIN[type]
        self.portee:float=STAT_PORTEE_MAX[type]
        self.reload:float=TEMPS_RECHARGEMENT_AVANT_ATTAQUE[type]
        self.vitesse_animation:float=DUREE_ANIMATION_ATTAQUE[type]
        self.hitbox:float=HITBOX[type]
        self.attaque_multiple:int=ATTAQUE_MULTIPLE.get(type,1)
        self.bonus_armor:dict[str,float]={} # c'est surtout pour les faiblesses de l'Unite , sert au calcul de degat bonus 
        self.bonus_attacks:dict[str,float]={}
        self.cooldown:float=0
        self.cooldown_animation:float=0
        self.cible_en_cours:Entite=None  #Entite ciblé par l'ia
        self.gen_type:str="Buildings"
    def distance_avec(self,cible:Entite):
        return math.hypot(self.x-cible.x,self.y-cible.y)
    def peut_attaquer(self, cible:Entite):
         if self.vivant:
          if self.cooldown_animation>0:
             return False
          if not cible.vivant or cible.equipe == self.equipe or self.cooldown > 0:
             return False
          portee_max=max(self.portee, self.hitbox+cible.hitbox+MARGE_MELEE_NON_BLOQUANTE) #on ajoute la marge pour pas bloquer l'attaque des légionnaires et des cataphractaires
          if abs(self.x-cible.x) > portee_max or abs(self.y -cible.y) > portee_max:
             return False
          distance=self.distance_avec(cible)
          trop_proche= distance < self.portee_min
          trop_loin=distance > portee_max
          return not trop_proche and not trop_loin
    def attaquer(self,cible:Entite):  
            if cible.vivant and self.vivant:    
             if self.attack_type=="melee":
                if not cible.armor_melee=="immortal":
                 armure=cible.armor_melee
                else:
                   return False
             elif self.attack_type=="pierce":
                armure=cible.armor_pierce
             degats_initiaux=(self.attack_base - armure)
             degats_bonus=0
             for type, bonus_value in self.bonus_attacks.items():
                if type in cible.bonus_armor:
                    degats_bonus = degats_bonus+max(0,bonus_value - cible.bonus_armor[type]) 
             degats_par_coup=max(1,(degats_initiaux+degats_bonus))
             degats_totaux=(self.attaque_multiple*degats_par_coup)
             cible.recevoir_degats(degats_totaux)
            else:
                return False
    def lancement_animation(self,cible:Entite):
        if self.peut_attaquer(cible):
            self.cooldown_animation=self.vitesse_animation
            self.cooldown=self.reload
            self.cible_en_cours=cible
            return "success"
        else:
            return "error"
    def recevoir_degats(self,degats_totaux):
        self.pv=self.pv-degats_totaux
        if self.pv <= 0:
            self.vivant=False
    def verifier_vivant(self):
        if self.vivant==False: #peut être pratique pour actualiser la liste des entités sans manipuler les attributs
            return False
        else:
            return True
    def actualiser_le_cooldown(self,temps:float):
        if self.vivant:
         if self.cooldown>0:
             self.cooldown=max(0,self.cooldown-temps) 
    def actualiser_animation_time(self,temps:float,autres_entites:list=None): #ajout d'argument facultatif pour gérer le cataphractaire
        if self.vivant:
         if self.cooldown_animation>0:
                    self.cooldown_animation=max(0,self.cooldown_animation-temps)
                    if self.cooldown_animation==0 and self.cible_en_cours:
                        if not self.type=="cataphractaire":
                         self.attaquer(self.cible_en_cours)
                         self.cible_en_cours=None
                        else:
                            self.attaquer(self.cible_en_cours,autres_entites)
                            self.cible_en_cours=None
class Unite(Entite):
    def __init__(self, id,x:float,y:float,type:str,equipe:str):
        super().__init__(id,x,y,type,equipe)
        self.vitesse:float=STAT_VITESSE[type]
        self.destx:float=float(x) #pour savoir où l'Unite doit aller
        self.desty:float=float(y)
        self.direction_x:float=0  #pour l'orientation des sprites 
        self.direction_y:float=0
        self.gen_type:str="Unites"
        self.chance:dict[str,float]={"Buildings":1,"Unites":1}
        self.cote=random.choice((-1.0,1.0)) #côté pour le glissement potentiel
        self.compteur_blocage:int=0
    def verifier_limites_OK(self,x:float,y:float,carte:map):
        if carte.est_dans_la_carte(x,y,self.hitbox):
            return True
        else:
            return False
    def appliquer_hors_limite(self,x:float,y:float,carte:map):
        x,y=carte.anti_hors_limite(x,y,self.hitbox)
        return x,y
    def definir_destination(self,x:float,y:float):
        self.destx=x
        self.desty=y
    def mise_a_jour_orientation(self,dx:float,dy:float):
        norme=math.hypot(dx,dy)
        if norme>0:
            x_normal=dx/norme
            y_normal=dy/norme
            seuil=math.sin(math.pi/8) #orientation en temps réel (0x pas d'orientation est(1) ou ouest(-1) , nord(1) ou sud(-1) pour y nord-est (1,1) , sud-ouest(-1,-1) ...
            if x_normal>seuil:
                self.direction_x=1
            elif x_normal<(-seuil):
                self.direction_x=-1
            else:
                self.direction_x=0
            if y_normal>seuil:
                self.direction_y=1
            elif y_normal<(-seuil):
                self.direction_y=-1
            else:
                self.direction_y=0
    def test_collision(self,x:float,y:float,autres_entites:list):  #pour réduire la taille de avancer
        for autre_Entite in autres_entites:
         if autre_Entite is self or not autre_Entite.vivant:
            continue
         dx=x-autre_Entite.x
         dy=y-autre_Entite.y   
         rayon_min=self.hitbox+autre_Entite.hitbox 
         if (abs(dx)>rayon_min or abs(dy)>rayon_min): #si la valeur absolue de la distance entre 2 unités est plus grande que la distance minimale pas de collision
            continue
         if math.hypot(dx,dy)<rayon_min-1e-9: # le 10 puissance -9 pour éviter des bugs de calculs sur les flottants
             return autre_Entite
        return None 
    def calcul_vecteur(self,x:float,y:float,x2:float,y2:float): #ce  sera plus court je crois
        vectx:float=x2-x #vecteur de direction
        vecty:float=y2-y
        return vectx,vecty
    def normalisation(self,vectx:float,vecty:float,distance:float):#normalisation pour avoir un vecteur unitaire
        vdeplx=(vectx/distance) 
        vdeply=(vecty/distance)
        return vdeplx,vdeply
    def calcul_distance(self,x:float,y:float):
        distance=math.hypot(x,y)  #racine de X²+Y²=Distance
        return distance
    def avancer(self,temps:float,autres_entites:list,carte:map):
        if self.vivant and self.vitesse>0 and self.cooldown_animation==0:
            intermedx,intermedy=self.calcul_vecteur(self.x,self.y,self.destx,self.desty)
            distance=self.calcul_distance(intermedx,intermedy)  
            if distance>=0.005:
                vdeplx,vdeply=self.normalisation(intermedx,intermedy,distance)
                pas_a_parcourir=min(distance,self.vitesse*temps)
                nouveaux=(vdeplx*pas_a_parcourir) #avancée en tuile selon x et y
                nouveauy=(vdeply*pas_a_parcourir)
                futurx=self.x+nouveaux 
                futury=self.y+nouveauy
                self.mise_a_jour_orientation(intermedx,intermedy)
                if not (self.verifier_limites_OK(futurx,futury,carte)):
                  futurx,futury=self.appliquer_hors_limite(futurx,futury,carte)   
                collisionneur=self.test_collision(futurx,futury,autres_entites)
                if collisionneur is None:
                  self.x=futurx
                  self.y=futury
                  return 0
                else:
                         dx,dy=self.calcul_vecteur(collisionneur.x,collisionneur.y,futurx,futury)
                         distance_future=self.calcul_distance(dx,dy)
                         if distance_future==0:
                            partie="entite_systeme"
                            erreur="erreur pendant la génération deux unités("+str(collisionneur.id)+" : "+str(collisionneur.type)+") et ("+str(self.id)+" : "+str(self.type)+")"
                            niveau=1
                            raport_erreur(partie,erreur,niveau)
                            return "error" # si l'apparition est mal faite une erreur sera renvoyé      
                         nx,ny=self.normalisation(dx,dy,distance_future) 
                         tx,ty=ny,-nx #vecteur tangente perpendiculaire à la normale (cf meca)
                         pscalaire=nouveaux*tx+nouveauy*ty
                         positions_possible=[]
                         if (abs(pscalaire)>1e-6): #le colisionneur arrive en biais, donc on glisse sur le bord
                             positions_possible.append((self.x+tx*pscalaire,self.y+ty*pscalaire))
                         else: #le colisionneur arrive en face (2 côtes possible G/D)
                             facteur_vitesse_evitement=0.5 # limiter la vitesse de l'unité pour un glissement moins brusque
                             evitement_cote=self.cote
                             positions_possible.append((self.x+tx*pas_a_parcourir*facteur_vitesse_evitement*evitement_cote,self.y+ty*pas_a_parcourir*facteur_vitesse_evitement*evitement_cote))
                             positions_possible.append((self.x-tx*pas_a_parcourir*facteur_vitesse_evitement*evitement_cote,self.y-ty*pas_a_parcourir*facteur_vitesse_evitement*evitement_cote))
                         for frac in (0.75,0.5,0.25,0.1):
                                 positions_possible.append((self.x+nouveaux*frac,self.y+nouveauy*frac)) #comme les autres unités sont en mouvement certaines collisions peuvent être temporaires , donc on réduit ça vitesse
                         for cx,cy in positions_possible:
                            if not self.verifier_limites_OK(cx,cy,carte):
                                     cx, cy = self.appliquer_hors_limite(cx, cy, carte)
                            if self.test_collision(cx,cy,autres_entites) is None:
                                self.x=cx
                                self.y=cy
                                return 0
                         self.compteur_blocage=self.compteur_blocage+1
                         if self.compteur_blocage>100:
                          partie="entite_systeme"
                          erreur="erreur de collision aucun espace disponible"
                          niveau=3
                          raport_erreur(partie,erreur,niveau)
                          self.compteur_blocage=0
                          return "error"
                         return "error"
    def attaquer(self,cible:Entite):
     if cible.vivant and self.vivant:    
             if self.attack_type=="melee":
                 if not cible.armor_melee=="immortal":
                     armure=cible.armor_melee
                 else:
                  return False
             elif self.attack_type=="pierce":
                armure=cible.armor_pierce
             degats_initiaux=(self.attack_base - armure)
             degats_bonus=0
             for type, bonus_value in self.bonus_attacks.items():
                if type in cible.bonus_armor:
                    degats_bonus = degats_bonus+max(0,bonus_value - cible.bonus_armor[type]) 
             
             #je rajoute la gestion de la chance ici et j'enlève les attaques multiples et autres qui concernaient que le chateau
             for type, proba in self.chance.items():
              if type==cible.gen_type:
               if random.random()<=proba: #entre 0 et 1 donc si  infétrieur à 0.8 on  est bien à 80% de chance d'avoir - ou égal à 0.8
                degats_totaux=max(1,(degats_initiaux+degats_bonus))
                cible.recevoir_degats(degats_totaux)
               else:
                return False
     else:
                return False
    def lancement_animation(self,cible:Entite):
        if self.peut_attaquer(cible):
                    self.cooldown_animation=self.vitesse_animation
                    self.cooldown=self.reload
                    self.cible_en_cours=cible
                    self.mise_a_jour_orientation(cible.x-self.x,cible.y-self.y)
                    return "success"
        else:
            return "error"       
class Chateau(Entite):
    def __init__(self, id,x:float,y:float,equipe:str):
        super().__init__(id,x,y,TYPE[0],equipe)
        self.bonus_armor={"Castle":0}
        #c'est 5 fleches par attaque pour le chateau donc 5* les degats, l'attribut est géré dans Entite maintenant
class Legionnaire(Unite):
   def __init__(self, id,x:float,y:float,equipe:str):
           super().__init__(id,x,y,TYPE[1],equipe)
   def verifier_shield_wall(self,autres_Entites:list):
       compteur=0
       for element in autres_Entites:
         if element is not self and element.vivant and element.type==self.type and element.equipe==self.equipe:
            if self.distance_avec(element)<=0.42:
             compteur=compteur+1
       if compteur>=4:
          return True
       else:
          return False
   def activer_shield_wall(self,autres_Entites:list):
     if self.verifier_shield_wall(autres_Entites):
       self.armor_pierce=12
     else:
        self.armor_pierce=6     
class Trebuchet(Unite):
    def __init__(self, id, x:float, y:float, equipe:str):
           super().__init__(id, x, y,TYPE[2],equipe)
           self.bonus_attacks:dict[str,float]={"Castle": 250}
           self.temps_mode:float=DUREE_CHANGEMENT_MODE[TYPE[2]]
           self.cooldown_temps_mode:float=0
           self.mode:str="immobile"
           self.changer_mode:bool=False
           self.chance:dict[str,float]={"Buildings":0.8,"Unites":0.15}
    def immobile(self):
       self.mode="immobile"
       self.chance={"Buildings":0.8,"Unites":0.15}
       self.vitesse=0
    def en_mouvement(self):
       self.mode="en-mouvement"
       self.chance={"Buildings":0,"Unites":0}
       self.vitesse=0.8
    def peut_attaquer(self,cible):
       if self.vivant and self.mode=="immobile"and self.changer_mode==False:
                 return super().peut_attaquer(cible)
       else:
          return False
    def initialiser_changer_mode(self):
       self.changer_mode=True
       self.cooldown_temps_mode=self.temps_mode
       self.vitesse=0
    def choisir_changer_mode(self):
       self.changer_mode=False
       if self.mode=="en-mouvement":
          self.immobile()
       else:
          self.en_mouvement()
    def actualiser_mode(self,temps:float):
       if self.vivant:
                if self.cooldown_temps_mode>0:
                    self.cooldown_temps_mode=max(0,self.cooldown_temps_mode-temps) 
                    if self.cooldown_temps_mode<=0:
                       if self.changer_mode==True:
                          self.choisir_changer_mode()
class Archer_Cavalerie_Lourde(Unite):
   def __init__(self, id, x:float, y:float, equipe:str):
                  super().__init__(id, x, y,TYPE[3],equipe)           
class Cataphractaire_Elite(Unite):
    def __init__(self, id, x:float, y:float,equipe:str):
                      super().__init__(id, x, y,TYPE[4],equipe)
    def attaquer(self,cible,autres_Entites:list): #j'enleve la gestion de la chance c'est inutile pour le cataphractaire
     if cible.vivant and self.vivant:    
             if self.attack_type=="melee":
                 if not cible.armor_melee=="immortal":
                    armure=cible.armor_melee
                 else:
                    return False
             elif self.attack_type=="pierce":
                armure=cible.armor_pierce
             degats_initiaux=(self.attack_base - armure)
             degats_bonus=0
             for type, bonus_value in self.bonus_attacks.items():
                if type in cible.bonus_armor:
                    degats_bonus = degats_bonus+max(0,bonus_value - cible.bonus_armor[type]) 
             degats_totaux=max(1,(degats_initiaux+degats_bonus))
             cible.recevoir_degats(degats_totaux)
             for element in autres_Entites:
                  if element is not self and element.vivant and element.gen_type==self.gen_type and element.equipe!=self.equipe and element is not cible:
                   if self.distance_avec(element)<=0.75:
                       cible2=element
                       if self.attack_type=="melee":
                         armure=cible2.armor_melee
                       elif self.attack_type=="pierce":
                           armure=cible2.armor_pierce
                       degats_initiaux=(self.attack_base - armure)
                       degats_bonus=0
                       for type, bonus_value in self.bonus_attacks.items():
                            if type in cible2.bonus_armor:
                                degats_bonus = degats_bonus+max(0,bonus_value - cible2.bonus_armor[type]) 
                       degats_totaux=max(1,(degats_initiaux+degats_bonus))
                       cible2.recevoir_degats(degats_totaux)
     else:
                return False
""" 
 [Utilisation]
  [main/système global]
    -Il faut appeller actualiser_animation_time , actualiser_cooldown , actualiser_mode et avancer à chaque tick
      -actualiser_mode et actualiser_cooldown prend en entrée le temps (dt) (envoyé par la clock)
      -actualiser_animation_time prend en entrée le temps (dt) et la liste des Entites de la map
      -avancer prend en entrée le temps (dt) , la liste des Entites de la map et la map elle même
    -Il faut mettre à jour la liste des Entites de map au fur et à mesure du jeu
      -suppression des Entites mortes, pour savoir si une entité est vivante on peut utiliser verifier_vivant() 

  [IA/formation/autre]
    -chaque Entite possède un id unique
    -chaque Entite possède un type qui permet de savoir si c'est le chateau ,  le legionnaire...
    -pas de modification de x et y (les attributs x et y  sont initialisés à la génération mais sont ensuite gérés en interne dans la sous-classe Unite)
    -pour se déplacer on utilise definir_destination
      -definir_destination prend en entrée  x et y représentant ici les coordonnées ciblées
    -pour attaquer on appelle peut_attaquer qui vérifier qu'on a le droit d'attaquer les cibles (ex: ennemis,vivant à portée temps de rechargement écoulé)
      -peut_attaquer prend en entrée cible (la cible chosi doit etre une autre Entite) et renvoie True ou False
    -Si peut_attaquer est True alors l'ia utilise lancement_animation qui ordonne à l'Unite d'attaquer la cible
      -lancement_animation prend en entrée la cible (la cible chosi doit etre une autre Entite)
      -au cas où la verif n'est pas effectuée et que les conditions ne sont pas vérifiées error sera renvoyé, sinon ce sera success , il faudrait que l'ia repertorie ces erreurs/succès avec des informations additionnnelles (position attaquant cible , id des deux entités... pour avoir le déroulé du combat)
    -Pour les légionnaires la méthode activer_shield_wall doit être appellé dans formation quand ce genre de formation est actif , la méthode verifier_shield_wall permet de vérifier que l'activation est bien possible et peut servir pour tester si formation fonctionne comme prévu
      -verifier_shiels_wall prend en entrée la liste des Entites sur la map (il n'est pas nécessaire de l'appeller selon moi)
      -activer_shield_wall prend en entrée la liste des Entites sur la map (nécessité de l'appeller régulièrement, voir en continu faudra voir)
    -Pour les Trebuchets on peut connaître son mode (en_mouvement ou immobile) grâce à son attribut mode (trebuchet.mode) et on peut changer ce mode avec la méthode initialiser_changer_mode
      -la méthode initialiser_changer_mode ne prend pas d'entrée autre que lui même self donc on laisse vide à l'appel
   [Moteur_graphique]
     -entite.x et entite.y représentent les coordonnées du centre de l'Unite
     -entite.hitbox donne le rayon de collision
     -pour lançer l'animation d'attaquer ou les anims facultatives de plier/déplier du Trebuchet :
     -vérifier self.cooldown_temps_mode>0 (Trebuchet)
     -vérifier self.cooldown_animation>0
   [liste des attributs]
          [Entite] :  commun à toutes les Entites (certains atiributs ne seront pas réutilisés dans les sous_classes  )
               [identification]
                    #self.id = id : id unique pour chaque Entite
                    #self.type = "mot" :type de l'Entite (castle ou legionnaire ou cavalerie (pour l'archer de cavalerie lourde) ou siege (pour le trebuchet) ou cataphractaire)
                    #self.equipe="mot" : l'équipe appartient l'Unite donc soit romains soit parthes
                    #self.gen_type="mot": type global "Unites" ou "Buildings" (Buildings fait référence au gen_type de chateau)
                [position]
                    #self.x=float(x) :coordonnées centre de l'Unite x
                    #self.y=float(y) : coordonnées centre de l'Unite y
                [statistiques]
                    [vie]
                        #self.pv_max=int : permet d'initialiser la vie de l'Unite et d'avoir une barre de vie
                        #self.pv=float : nombre de pv restant de l'Unite
                        #self.vivant=booléen : statut de l'Unite True si en vie False si mort
                    [Armure]             
                        #self.armor_melee=float : armure contre les attaques proches( de mélée)
                        #self.armor_pierce=float : armure contre les attaques distantess (tranchantes:pierce)
                        #self.bonus_armor={} : c'est surtout pour les faiblesses de l'Unite , sert au calcul de degat bonus (ici seul chateau a une faiblesse contre les trebuchets)
                    [Attaque]
                        #self.attack_base=float : stat d'attaque
                        #self.attack_type="melee"   : définit si l'attaque vise l'armure pierce ou melee
                        #self.bonus_attacks={} : bonus qui s'applique sur l'armure du même nom dans bonus_armor (ici seul les Trebuchets ont des degats bonus contre le chateau)
                        #self.portee=float : portée maximum de l'attaque
                        #self.portee_min=float : attaque rendu possible seulement si l'Unite cible est plus loin ou égal à la porté min (les balistes n'attaquent pas au corps à corps)
                        #self.attaque_multiple=int  : nombres d'attaques en même temps (utile pour le chateau qui doit tirer 5 flèches donc 5*les degats d'une flèche)   
                    [durrée rechargement]            
                        self.reload=float :rechargement avant attaque
                        self.vitesse_animation=float : durrée animation_attaque
                    [collision]          
                        self.hitbox=0
                [cooldown] 
                    #self.cooldown_animation=float :temps de recharge restante avant nouvelle atatque
                    #self.cooldown=float :temps restant de l'animation d'attaque
                [cible]
                    #self.cible_en_cours=None  :Entite ciblé par l'ia
           [Unite] : attributs additionnels spécifiques aux Unites
                [statistiques]
                    #self.vitesse=float : vitesse de l'Unite
                    #self.chance={"Buildings":1,"Unites":1} : chance de toucher la cible selon si c'est une Unite ou un bâtiment(le chateau)
                [destination_orientation]
                    #self.destx=float(x) :destination x de l'Unite
                    #self.desty=float(y) :destination y de l'Unite
                    #self.direction_x=0  :pour l'orientation des sprites suivant gauche/droite 1 droite -1 gauche 0 pas d'orientation suivant x
                    #self.direction_y=0  :pour l'orientation des sprites suivant haut/bas 1 haut -1 bas 0 pas d'orientation suivant y
           [Trebuchet]
                [mode]
                    #self.mode="mot" : donne le mode actuel du Trebuchet soit "immobile" correspond à l'état déplié ou mobile correspond à l'état plié
                    #self.changer_mode=boolen : indique si Trebuchet est actuellement en train de changer de mode
                    #self.cooldown_temps_mode=float : temps restant avant de changer de mode
                    #self.temps_mode=float : temps nécessaire pour changer de mode


               
           
""" 
