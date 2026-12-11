import pygame
import math

from base_systeme.entite_systeme import Entite
from base_systeme.entite_systeme import Unite
from moteur_graphique.animation import Animation
from moteur_graphique.texture_manager import TextureManager
from moteur_graphique.texture import Texture
from moteur_graphique.camera import Camera
from moteur_graphique.window import Window
from moteur_graphique.math_help import list_sprite_reorganisation, get_iso_direction
from moteur_graphique.engine_data import UNIT_PREFIXES, PROJECTILES_CONFIG

class Engine:
    def __init__(self, w: int, h: int, name: str) -> None:
        self.width: int = w
        self.height: int = h
        self.name: str = name

        self._window: Window = Window(self.width, self.height, self.name)
        self._texture_manager: TextureManager = TextureManager()
        self._camera = Camera()

    def get_camera(self) -> Camera:
        return self._camera

    def init_engine(self) -> None:
        self._window.init_pygame()
        self._window.window()
        self.load_texture()

    # Charge toutes les textures
    def load_texture(self) -> None:
        path: str = "moteur_graphique/Texture/"
        self._texture_manager.load_all_assets(path)

    # Est ce que un objet e rendre est visible a l'ecran
    def _is_visible(self, x: int, y: int, w: int, h: int) -> bool:
        return (
                x + w >= 0
                and x <= self.width
                and y + h >= 0
                and y <= self.height
        )

    # Dessine le sol
    def draw_floor(self, size: int) -> None:
        screen_co: tuple[int, int] = (self.width, self.height)
        sizew: int = int(self._camera.get_new_size())
        sizeh: int = int((self._camera.get_base_size() / 2) * self._camera.get_zoom_value())

        surface: pygame.Surface = self._texture_manager.get_texture("GROUND_TEXTURE").get_texture(
            self._camera.get_zoom())
        tile_w: int = surface.get_width()
        tile_h: int = surface.get_height()

        # Projection inverse des 4 coins de la fenetre
        corners: list[tuple[float, float]] = [
            self._camera.screen_to_game(screen_co, (0, 0)),
            self._camera.screen_to_game(screen_co, (self.width, 0)),
            self._camera.screen_to_game(screen_co, (0, self.height)),
            self._camera.screen_to_game(screen_co, (self.width, self.height)),
        ]

        # Bornes visibles (+ marge de 1 tuile) bridees a la taille de la carte
        i_min: int = max(-size, math.floor(min(c[0] for c in corners)) - 1)
        i_max: int = min(size, math.ceil(max(c[0] for c in corners)) + 2)
        j_min: int = max(-size, math.floor(min(c[1] for c in corners)) - 1)
        j_max: int = min(size, math.ceil(max(c[1] for c in corners)) + 2)

        liste: list[tuple[pygame.Surface, tuple[int, int]]] = []
        for i in range(i_min, i_max):
            for j in range(j_min, j_max):
                center: tuple[int, int] = self._camera.get_screen_position(screen_co, (i, j))
                top_left: tuple[int, int] = (center[0] - sizew, center[1] - sizeh)

                if self._is_visible(top_left[0], top_left[1], tile_w, tile_h):
                    liste.append((surface, top_left))

        self._window.get_screen().blits(liste, doreturn=False)

    # Affiche un sprite
    def display_sprite(self, sprite: str, position: tuple[float, float], frame: int = 0, angle: float = 0.0) -> None:
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), position)

        surface: pygame.Surface
        sprite_center: tuple[int, int]
        if self._texture_manager.is_animation_present(sprite):
            animation: Animation = self._texture_manager.get_animation(sprite)
            nb_frames: int = len(animation.animation)
            animation_frame: Texture = animation.get_frames(frame % nb_frames)

            surface = animation_frame.get_texture(self._camera.get_zoom())
            sprite_center = animation_frame.get_center(self._camera.get_zoom())
        else:
            # TODO : Actuellement aucun systeme de gestion si une texture est manquante il faut l'ajouter
            texture: Texture = self._texture_manager.get_texture(sprite)
            surface = texture.get_texture(self._camera.get_zoom())
            sprite_center = texture.get_center(self._camera.get_zoom())

        top_left: tuple[int, int]
        if angle != 0.0:
            marge: int = surface.get_width() + surface.get_height()
            if not self._is_visible(center[0] - marge // 2, center[1] - marge // 2, marge, marge):
                return

            colorkey = surface.get_colorkey()
            surface = pygame.transform.rotate(surface, angle)
            if colorkey is not None:
                surface.set_colorkey(colorkey)

            rect: pygame.Rect = surface.get_rect(center=center)
            top_left = (rect.x, rect.y)
        else:
            top_left = (center[0] - sprite_center[0], center[1] - sprite_center[1])

        if self._is_visible(top_left[0], top_left[1], surface.get_width(), surface.get_height()):
            self._window.get_screen().blit(surface, top_left)

    def render_all_sprites(self, liste_units: list[Entite]) -> None:
        liste_units = list_sprite_reorganisation(liste_units)

        for entite in liste_units:
            if isinstance(entite, Unite) and entite.type in UNIT_PREFIXES:
                self.render_unite(entite, UNIT_PREFIXES[entite.type])
            else:
                self.render_building(entite)

    def render_unite(self, unite: Unite, nom: str) -> None:
        direction: str = get_iso_direction(unite)
        suffixe: str = "_W"
        frame: int = 0

        if unite.type == "trebuchet" and (unite.mode == "immobile" or unite.cooldown_temps_mode > 0):
            nom = "TREBU"

        if nom == "TREBU" and unite.cooldown_temps_mode > 0:
            suffixe = "_C"
            nom_complet = nom + suffixe + direction
            nb_frames = self._texture_manager.get_animation_nb_frames(nom_complet)

            if unite.mode == "en-mouvement":
                progression = 1.0 - (unite.cooldown_temps_mode / unite.temps_mode)
            else:
                progression = unite.cooldown_temps_mode / unite.temps_mode

            frame = min(int(progression * nb_frames), nb_frames - 1)

        elif unite.cooldown_animation > 0:
            suffixe = "_A"
            nom_complet = nom + suffixe + direction
            nb_frames = self._texture_manager.get_animation_nb_frames(nom_complet)
            progression = 1.0 - (unite.cooldown_animation / unite.vitesse_animation)
            frame = min(int(progression * nb_frames), nb_frames - 1)

        elif nom == "TREBU" and unite.mode == "immobile":
            suffixe = "_F"

        elif math.hypot(unite.destx - unite.x, unite.desty - unite.y) > 0.1:
            frame = (pygame.time.get_ticks() // 100) + unite.id

        nom_complet = nom + suffixe + direction
        self.display_sprite(nom_complet, (unite.x, unite.y), frame)

    def draw_entity_hitbox(self, entity: Entite) -> None:
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), (entity.x, entity.y))

        # Compensation isometrique (rotation 45 degre et ratio 2:1)
        rayon_x: int = int(entity.hitbox * self._camera.get_new_size() * math.sqrt(2))
        rayon_y: int = rayon_x // 2

        rect_englobant: pygame.Rect = pygame.Rect(center[0] - rayon_x, center[1] - rayon_y, rayon_x * 2, rayon_y * 2)
        pygame.draw.ellipse(self._window.get_screen(), (255, 0, 0), rect_englobant, width=1)

    def render_projectiles(self, liste_units: list[Entite]) -> None:
        for entite in liste_units:
            if (
                    entite.cooldown_animation > 0
                    and entite.cible_en_cours is not None
                    and entite.type in PROJECTILES_CONFIG
            ):
                proj_sprite, seuil, hauteur, rotate = PROJECTILES_CONFIG[entite.type]
                progression: float = 1.0 - (entite.cooldown_animation / entite.vitesse_animation)

                if progression > seuil:
                    vol: float = (progression - seuil) / (1.0 - seuil)
                    depart_x: float = entite.x - hauteur
                    depart_y: float = entite.y - hauteur
                    cible_x: float = entite.cible_en_cours.x
                    cible_y: float = entite.cible_en_cours.y

                    positionx: float = depart_x + (cible_x - depart_x) * vol
                    positiony: float = depart_y + (cible_y - depart_y) * vol

                    frame_proj: int = 0
                    if self._texture_manager.is_animation_present(proj_sprite):
                        nb_frames_proj: int = self._texture_manager.get_animation_nb_frames(proj_sprite)
                        frame_proj = min(int(vol * nb_frames_proj), nb_frames_proj - 1)

                    angle: float = 0.0
                    if rotate:
                        start_screen = self._camera.get_screen_position((self.width, self.height), (depart_x, depart_y))
                        target_screen = self._camera.get_screen_position((self.width, self.height), (cible_x, cible_y))
                        dx: int = target_screen[0] - start_screen[0]
                        dy: int = target_screen[1] - start_screen[1]
                        angle = math.degrees(math.atan2(-dy, dx))

                    self.display_sprite(proj_sprite, (positionx, positiony), frame_proj, angle)

    def render_building(self, entitie: Entite) -> None:
        if entitie.type == "chateau":
            self.display_sprite("CASTLE", (entitie.x, entitie.y))


    # Rendu de la fenetre
    def render(self, liste_units: list[Entite]) -> None:
        self._window.get_screen().fill((0, 0, 0))

        self.draw_floor(120)

        self.render_all_sprites(liste_units)
        self.render_projectiles(liste_units)

        for unite in liste_units:
            self.draw_entity_hitbox(unite)

    def quit(self) -> None:
        self._window.quit()
