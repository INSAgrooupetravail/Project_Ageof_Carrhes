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

TAILLE_MINIMAP: int = 220
COULEURS_EQUIPES: dict[str, tuple[int, int, int]] = {"rouge": (220, 40, 40), "bleue": (40, 90, 230)}
COULEUR_SHIELD_WALL: tuple[int, int, int] = (0, 230, 255)

class Engine:
    def __init__(self, w: int, h: int, name: str) -> None:
        self.width: int = w
        self.height: int = h
        self.name: str = name

        self._window: Window = Window(self.width, self.height, self.name)
        self._texture_manager: TextureManager = TextureManager()
        self._camera = Camera()

        self.afficher_minimap: bool = True

    def get_camera(self) -> Camera:
        return self._camera

    def init_engine(self) -> None:
        self._window.init_pygame()
        self._window.window()
        self.load_texture()

    # Charge toutes les textures
    def load_texture(self) -> None:
        path: str = "Texture/"
        self._texture_manager.load_all_assets(path)

    # Dessine une tuile du sol
    def draw_tile(self, texture_name: str, position: tuple[float, float], line_color: bool) -> None:
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), position)

        sizew: int = int(self._camera.get_new_size())
        sizeh: int = int((self._camera.get_base_size() / 2) * self._camera.get_zoom_value())

        surface: pygame.Surface = self._texture_manager.get_texture(texture_name).get_texture(self._camera.get_zoom())

        top_left: tuple[int, int] = (center[0] - sizew , center[1] - sizeh)
        self._window.get_screen().blit(surface, top_left)

        if line_color:
            points: list[tuple[int, int]] = [
                (center[0], center[1] - sizeh),  # haut
                (center[0] - sizew, center[1]),  # gauche
                (center[0], center[1] + sizeh),  # bas
                (center[0] + sizew, center[1])   # droite
            ]

            pygame.draw.polygon(self._window.get_screen(), (0, 0, 0), points, width=1)

    # Dessine le sol
        # Dessine le sol, seulement les tuiles visibles a l'ecran
    def draw_floor(self, size: int) -> None:
        sizew: float = self._camera.get_base_size() * self._camera.get_zoom_value()
        sizeh: float = sizew / 2
        xs: list[float] = []
        ys: list[float] = []
        for sx, sy in ((0, 0), (self.width, 0), (0, self.height), (self.width, self.height)):
            a: float = (sx - self.width / 2 + self._camera.cam_x) / sizew    # vaut x - y
            b: float = (sy - self.height / 2 + self._camera.cam_y) / sizeh   # vaut x + y
            xs.append((a + b) / 2)
            ys.append((b - a) / 2)
        for i in range(max(-size, int(min(xs)) - 2), min(size, int(max(xs)) + 2)):
            for j in range(max(-size, int(min(ys)) - 2), min(size, int(max(ys)) + 2)):
                self.draw_tile("GROUND_TEXTURE", (i, j), True)

    # Affiche un sprite
    def display_sprite(self, sprite: str, position: tuple[float, float], frame: int = 0) -> None:
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), position)

        surface: pygame.Surface
        sprite_center: tuple[int, int]
        if self._texture_manager.is_animation_present(sprite):
            # On recupere l'animation et la frame precise a afficher
            animation: Animation = self._texture_manager.get_animation(sprite)
            nb_frames: int = len(animation.animation)
            animation_frame: Texture = animation.get_frames(frame % nb_frames)

            surface = animation_frame.get_texture(self._camera.get_zoom())
            sprite_center =  animation_frame.get_center(self._camera.get_zoom())
        else:
            # On recupere la texture sinon
            # TODO : Actuellement aucun systeme de gestion si une texture est manquante il faut l'ajouter
            texture: Texture = self._texture_manager.get_texture(sprite)
            surface = texture.get_texture(self._camera.get_zoom())
            sprite_center = texture.get_center(self._camera.get_zoom())

        top_left: tuple[int, int] = (center[0] - sprite_center[0], center[1] - sprite_center[1])

        self._window.get_screen().blit(surface, top_left)

    def render_all_sprites(self, liste_units: list[Entite]) -> None:
        liste_units = list_sprite_reorganisation(liste_units)

        for unite in liste_units:
            if isinstance(unite, Unite):
                match unite.type:
                    case "trebuchet":
                        self.render_unite(unite, "PTREB")
                    case "legionnaire":
                        self.render_unite(unite, "LEGIO")
                    case "Archer_Cavalerie_Lourde":
                        self.render_unite(unite, "HCVAR")
                    case "cataphractaire":
                        self.render_unite(unite, "CATAP")
                    case _:
                        print(unite.type)

            else:
                pass

    def render_unite(self, unite: Unite, nom: str) -> None:
        direction: str = get_iso_direction(unite)
        suffixe: str = "_W"
        frame: int = 0

        if unite.type == "trebuchet" and unite.cooldown_temps_mode > 0:
            nom = "TREBU"
            suffixe = "_C"  # Un seul suffixe pour les deux actions

            nom_complet: str = nom + suffixe + direction
            nb_frames: int = self._texture_manager.get_animation_nb_frames(nom_complet)

            # Gestion de pliage et depliage, lecture de l'animation inverser
            progression: float
            if unite.mode == "en-mouvement":
                # Depliage de 1 a 3
                progression = 1.0 - (unite.cooldown_temps_mode / unite.temps_mode)
            else:
                # Pliage de 3 a 1
                progression = unite.cooldown_temps_mode / unite.temps_mode

            frame = min(int(progression * nb_frames), nb_frames - 1)

        elif unite.type == "trebuchet" and unite.mode == "immobile":
            nom = "TREBU"
            suffixe = "_F"

        elif math.hypot(unite.destx - unite.x, unite.desty - unite.y) > 0.1:
            frame = (pygame.time.get_ticks() // 100) + unite.id

        animation_final: str = nom + suffixe + direction
        self.display_sprite(animation_final, (unite.x, unite.y), frame)

    def draw_entity_hitbox(self, entity: Entite) -> None:
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), (entity.x, entity.y))

        # Compensation isometrique (rotation 45 degre et ratio 2:1)
        rayon_x: int = int(entity.hitbox * self._camera.get_new_size() * math.sqrt(2))
        rayon_y: int = rayon_x // 2

        rect_englobant: pygame.Rect = pygame.Rect(center[0] - rayon_x, center[1] - rayon_y, rayon_x * 2, rayon_y * 2)
                # Couleur de l'equipe, ou cyan (trait plus epais) si le legionnaire a le shield wall
        en_shield_wall: bool = entity.type == "legionnaire" and entity.armor_pierce > 6
        couleur: tuple[int, int, int] = COULEUR_SHIELD_WALL if en_shield_wall else COULEURS_EQUIPES.get(entity.equipe, (255, 0, 0))
        pygame.draw.ellipse(self._window.get_screen(), couleur, rect_englobant, width=2 if en_shield_wall else 1)

    # Barre de vie au-dessus des unites blessees
    def draw_health_bar(self, entity: Entite) -> None:
        if entity.pv >= entity.pv_max:
            return
        zoom: float = self._camera.get_zoom_value()
        center: tuple[int, int] = self._camera.get_screen_position((self.width, self.height), (entity.x, entity.y))
        largeur: int = max(8, int(entity.hitbox * 120 * zoom))
        haut: int = center[1] - int((40 + entity.hitbox * 60) * zoom)
        gauche: int = center[0] - largeur // 2
        ratio: float = max(0.0, entity.pv / entity.pv_max)
        ecran: pygame.Surface = self._window.get_screen()
        pygame.draw.rect(ecran, (90, 0, 0), pygame.Rect(gauche, haut, largeur, 4))
        pygame.draw.rect(ecran, (0, 210, 0), pygame.Rect(gauche, haut, int(largeur * ratio), 4))

    # Projectiles visibles : fleches, volees du chateau, boulets des trebuchets
    def draw_projectiles(self, liste_units: list[Entite]) -> None:
        ecran: pygame.Surface = self._window.get_screen()
        zoom: float = self._camera.get_zoom_value()
        for unite in liste_units:
            cible = unite.cible_en_cours
            if cible is None or unite.cooldown_animation <= 0 or unite.attack_type != "pierce":
                continue
            # Le projectile part au debut de l'animation et touche a la fin
            progression: float = 1.0 - unite.cooldown_animation / unite.vitesse_animation
            x: float = unite.x + (cible.x - unite.x) * progression
            y: float = unite.y + (cible.y - unite.y) * progression
            px, py = self._camera.get_screen_position((self.width, self.height), (x, y))
            hauteur: int = int(math.sin(progression * math.pi) * 40 * zoom)   # trajectoire en cloche
            if unite.type == "trebuchet":
                pygame.draw.circle(ecran, (40, 40, 40), (px, py - hauteur), max(3, int(6 * zoom)))
            else:
                pygame.draw.circle(ecran, (250, 230, 120), (px, py - hauteur), max(2, int(3 * zoom)))

    # ------------------------------------------------------------------ minimap
    def _minimap_centre(self) -> tuple[float, float, float]:
        k: float = TAILLE_MINIMAP / 240                      # 240 = largeur de la carte (x - y va de -120 a 120)
        cx: float = self.width - TAILLE_MINIMAP / 2 - 10
        cy: float = self.height - TAILLE_MINIMAP / 4 - 10
        return cx, cy, k

    def _vers_minimap(self, x: float, y: float) -> tuple[int, int]:
        cx, cy, k = self._minimap_centre()
        return int(cx + (x - y) * k), int(cy + (x + y) * k / 2)

    def draw_minimap(self, liste_units: list[Entite]) -> None:
        if not self.afficher_minimap:
            return
        ecran: pygame.Surface = self._window.get_screen()
        losange = [self._vers_minimap(x, y) for x, y in ((-60, -60), (60, -60), (60, 60), (-60, 60))]
        pygame.draw.polygon(ecran, (60, 90, 40), losange)
        pygame.draw.polygon(ecran, (230, 230, 230), losange, width=1)
        for unite in liste_units:
            couleur = (250, 250, 250) if unite.type == "chateau" else COULEURS_EQUIPES.get(unite.equipe, (255, 255, 255))
            rayon: int = 4 if unite.type in ("chateau", "trebuchet") else 1
            pygame.draw.circle(ecran, couleur, self._vers_minimap(unite.x, unite.y), rayon)
        # Rectangle de la zone visible a l'ecran
        _, _, k = self._minimap_centre()
        sizew: float = self._camera.get_base_size() * self._camera.get_zoom_value()
        a: float = self._camera.cam_x / sizew                  # x - y au centre de l'ecran
        b: float = self._camera.cam_y / (sizew / 2)            # x + y au centre de l'ecran
        cx, cy = self._vers_minimap((a + b) / 2, (b - a) / 2)
        largeur: int = int(self.width / sizew * k)
        hauteur: int = int(self.height / (sizew / 2) * k / 2)
        pygame.draw.rect(ecran, (255, 255, 0), pygame.Rect(cx - largeur // 2, cy - hauteur // 2, largeur, hauteur), width=1)

    # Clic sur la minimap : centre la camera sur ce point. Renvoie True si le clic etait dessus.
    def clic_minimap(self, position: tuple[int, int]) -> bool:
        if not self.afficher_minimap:
            return False
        cx, cy, k = self._minimap_centre()
        a: float = (position[0] - cx) / k                      # x - y
        b: float = (position[1] - cy) / (k / 2)                # x + y
        x, y = (a + b) / 2, (b - a) / 2
        if abs(x) > 60 or abs(y) > 60:
            return False
        sizew: float = self._camera.get_base_size() * self._camera.get_zoom_value()
        self._camera.cam_x = int((x - y) * sizew)
        self._camera.cam_y = int((x + y) * sizew / 2)
        return True

    # Rendu de la fenetre
    def render(self, liste_units: list[Entite]) -> None:
        self._window.get_screen().fill((0, 0, 0))

        self.draw_floor(60)

        for unite in liste_units:
            self.draw_entity_hitbox(unite)

        self.render_all_sprites(liste_units)

        for unite in liste_units:
            self.draw_health_bar(unite)

        self.draw_projectiles(liste_units)
        self.draw_minimap(liste_units)
        
    def quit(self) -> None:
        self._window.quit()
