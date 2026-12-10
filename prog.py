import pygame
from base_systeme.enregistrer_log import *
from moteur_graphique.engine import Engine
from base_systeme.Clock_systeme import Clock
from base_systeme.gestion_erreur import initialisationRE,raport_erreur
class Prog:
    def __init__(self) -> None:
        self.width = 1280
        self.height = 720
        self.engine = Engine(self.width, self.height, "test")
        self.liste_units = []
        self.log=Enregistrer_Log()
        self.clock=Clock(60)

    def init_prog(self) -> None:
        initialisationRE(self,self.log)
        self.engine.init_engine()

    def run(self) -> None:
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False

            # Gestion de de la fenetre

            self.engine.render(self.liste_units)

            pygame.display.flip()

            dt=self.clock.actualiser_clock()

    def quit_prog(self) -> None:
        self.running=False
        raport_erreur("n","n",0)
        self.engine.quit()