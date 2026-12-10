"""Point d'entrée demandé par le sujet : Carrhae(...) lance une bataille et renvoie son résultat."""
from IA.generaux import Bedlam, ROMAINS, PARTHES
from moteur_de_jeu.simulation import Simulation, PAS


def _creer_general(ia, equipe):
    if ia is None:
        return Bedlam(equipe)
    if isinstance(ia, type):         # on a reçu une classe (ex : Crassus) : on la crée
        return ia(equipe)
    return ia                        # on a reçu un général déjà créé


def Carrhae(roman_ai=None, parthian_ai=None, n_legionaries=60, n_cataphracts=20,
            n_cavalry_archers=20, n_trebuchets=3, roman_start_position="W", seed=None,
            headless=False, speed=1):
    simulation = Simulation(_creer_general(roman_ai, ROMAINS), _creer_general(parthian_ai, PARTHES),
                            n_legionaries, n_cataphracts, n_cavalry_archers, n_trebuchets,
                            roman_start_position, seed)
    if headless:
        while simulation.boucle_simulation(PAS) is None:
            pass
    else:
        from prog import Prog                    # pygame n'est chargé qu'avec l'affichage
        prog = Prog(simulation, speed)
        prog.init_prog()
        prog.run()
        prog.quit_prog()
    return simulation.resultat()