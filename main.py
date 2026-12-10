from carrhes import Carrhae
from IA.crassus import Crassus
from IA.surena import Surena

def main() -> None:
    resultat = Carrhae(roman_ai=Crassus, parthian_ai=Surena, headless=False)
    print("Vainqueur :", resultat["vainqueur"], "après", resultat["duree"], "s")


if __name__ == '__main__':
    main()