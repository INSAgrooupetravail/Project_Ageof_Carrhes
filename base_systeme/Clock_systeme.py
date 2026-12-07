import pygame
from datetime import *
from base_systeme.gestion_erreur import raport_erreur
class Clock:
    def __init__(self,frame,mv=1):
        self.horloge=pygame.time.Clock()
        self.multiplicateur_vitesse=mv
        self.fps=frame
        self.chrono=timedelta(0)
    def actualiser_clock(self):
        temps_ecoule_enms=self.horloge.tick(self.fps)
        temps_ecoule_final=(temps_ecoule_enms/1000)*self.multiplicateur_vitesse
        self.chrono=self.chrono+timedelta(milliseconds=(temps_ecoule_enms*self.multiplicateur_vitesse))
        return temps_ecoule_final
    def get_temps(self):
        if (self.chrono.total_seconds()<3600):
         milisecondes=(self.chrono.microseconds//1000)
         minutes=self.chrono.seconds//60
         secondes=0
         if ((self.chrono.seconds-minutes*60)>0):
          secondes=self.chrono.seconds-minutes*60
         if (minutes!=0):
          temps=str(minutes) +'min '+str(secondes)+'s '+str(milisecondes)+'ms'
         else:
          if (secondes!=0):
           temps=str(secondes)+'s '+str(milisecondes)+'ms'
          else:
           temps=str(milisecondes)+'ms'
         return str(temps)
        else:
           partie:str="Clock"
           nom:str="la simulation a dépassé 1 heure"
           niveau:int=1
           raport_erreur(partie,nom,niveau)
    def get_temps2(self):
            if (self.chrono.total_seconds()<3600):
             minutes=self.chrono.seconds//60
             secondes=0
             if ((self.chrono.seconds-minutes*60)>0):
              secondes=self.chrono.seconds-minutes*60 #la simulation dure moins d'1h normalement
             temps=str(minutes) +':'+str(secondes)
             return str(temps)
            else:
               partie:str="Clock"
               nom:str="la simulation a dépassé 1 heure"
               niveau:int=1
               raport_erreur(partie,nom,niveau)
    def changer_vitesse(self,mv):
        self.multiplicateur_vitesse=mv
    def reinitialiser_clock(self,frame,mv=1):
        self.horloge=pygame.time.Clock()
        self.multiplicateur_vitesse=mv
        self.fps=frame
        self.chrono=timedelta(0)
  

