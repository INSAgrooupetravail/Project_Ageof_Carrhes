import pygame
from base_systeme.enregistrer_log import *
from moteur_graphique.engine import Engine
from base_systeme.Clock_systeme import Clock
from base_systeme.gestion_erreur import initialisationRE,raport_erreur

FPS = 60
VITESSE_CAMERA = 15
VITESSES = [0.25, 0.5, 1, 2, 4, 8]

class Prog:
    def __init__(self, simulation, vitesse=1) -> None:
        self.width = 1280
        self.height = 720
        self.engine = Engine(self.width, self.height, "FormAItions - Carrhes")
        self.log=Enregistrer_Log()
        self.clock=Clock(FPS, vitesse)
        self.simulation = simulation
        self.vitesse = vitesse
        self.pause = False
        self.running = False
    def init_prog(self) -> None:
        initialisationRE(self,self.log)
        self.engine.init_engine()

    def gerer_evenement(self, event) -> None:
        camera = self.engine.get_camera()
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.MOUSEWHEEL:
            camera.zoom() if event.y > 0 else camera.unzoom()
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_SPACE:
                self.pause = not self.pause
            elif event.key in (pygame.K_PLUS, pygame.K_KP_PLUS, pygame.K_EQUALS):
                self.changer_vitesse(+1)
            elif event.key in (pygame.K_MINUS, pygame.K_KP_MINUS, pygame.K_6):
                self.changer_vitesse(-1)

    def changer_vitesse(self, sens: int) -> None:
        proche = min(VITESSES, key=lambda v: abs(v - self.vitesse))
        i = max(0, min(len(VITESSES) - 1, VITESSES.index(proche) + sens))
        self.vitesse = VITESSES[i]
        self.clock.changer_vitesse(self.vitesse)

    def deplacer_camera(self) -> None:
        camera = self.engine.get_camera()
        touches = pygame.key.get_pressed()
        if touches[pygame.K_LEFT]:
            camera.move_x(-VITESSE_CAMERA)
        if touches[pygame.K_RIGHT]:
            camera.move_x(VITESSE_CAMERA)
        if touches[pygame.K_UP]:
            camera.move_y(-VITESSE_CAMERA)
        if touches[pygame.K_DOWN]:
            camera.move_y(VITESSE_CAMERA)

    def run(self) -> None:
        self.running = True
        while self.running:
            for event in pygame.event.get():
                self.gerer_evenement(event)
            self.deplacer_camera()

            dt = self.clock.actualiser_clock()      # toujours appelé, pour garder le rythme
            if not self.pause:
                self.simulation.boucle_simulation(dt)

            self.engine.render([u for u in self.simulation.liste_units if u.vivant])
            pygame.display.flip()
            self.afficher_titre()

    def afficher_titre(self) -> None:
        sim = self.simulation
        etat = "PAUSE" if self.pause else f"x{self.vitesse}"
        texte = f"Carrhes - {sim.temps:5.0f} s - {etat}"
        if sim.vainqueur is not None:
            texte += f" - Fin : {sim.resultat()['vainqueur']}"
        pygame.display.set_caption(texte)

    def quit_prog(self) -> None:
        self.running = False
        self.engine.quit()