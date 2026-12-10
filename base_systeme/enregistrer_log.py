from base_systeme.sauvegarder_log import sauvegarderl
from base_systeme.gestion_erreur import raport_erreur
import datetime
import os
class Enregistrer_Log:
    def __init__(self):
        self.i=1
        self.list_log=[]
        self.list_afficher=[]
        os.makedirs('logs',exist_ok=True)
    def enregistrer(self,time,nom_ia:str,equipe:str,id:str,decision:str,justification:str):
        self.list_log.append([str(time),nom_ia,equipe,id,decision,justification])
        self.mise_a_jour_affichage_liste(time,equipe,id,decision)
    def sauvegarder(self,erreur):
        sauvegarde='logs/'+'log'+str(self.i)+'.txt'
        while os.path.isfile(sauvegarde) is not False:
            self.i=self.i+1
            sauvegarde='logs/'+'log'+str(self.i)+'.txt'
        date=datetime.datetime.now()
        date_str=str(str(date.day) + "/" + str(date.month) + ' termine a '+ str(date.hour) + ":" + str(date.minute))
        self.en_tete="--------------------decisions de l'ia du "+ date_str+" de la simulation numero " + str(self.i)+"--------------------"
        self.list_log.append([erreur])
        partie,nom,niveau=sauvegarderl(self.list_log,sauvegarde,self.en_tete)
        if niveau!=0:
         raport_erreur(partie,nom,niveau)
        else:
            print("pas de pb") #on écrira pas les succès intermediaires pas besoin
    def mise_a_jour_affichage_liste(self,time,equipe:str,id:str,decision:str):
        if len(self.list_afficher)>=10:
            self.list_afficher.pop(0)
            self.list_afficher.append([str(time),equipe,id,decision])
        else:
            self.list_afficher.append([str(time),equipe,id,decision])
    def recup_la(self):
        return self.list_afficher
    def enregistrer_erreur_succes(self,erreur): 
         self.sauvegarder(erreur)