import pygame
from datetime import *
class Gestion_de_la_clock:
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
    def get_temps2(self):
            minutes=self.chrono.seconds//60
            secondes=0
            if ((self.chrono.seconds-minutes*60)>0):
             secondes=self.chrono.seconds-minutes*60
            temps=str(minutes) +':'+str(secondes)
            return str(temps)
    def changer_vitesse(self,mv):
        self.multiplicateur_vitesse=mv
    def reinitialiser_clock(self,frame,mv=1):
        self.horloge=pygame.time.Clock()
        self.multiplicateur_vitesse=mv
        self.fps=frame
        self.chrono=timedelta(0)
  

