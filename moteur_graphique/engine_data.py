UNIT_PREFIXES: dict[str, str] = {
        "trebuchet": "PTREB",
        "legionnaire": "LEGIO",
        "Archer_Cavalerie_Lourde": "HCVAR",
        "cataphractaire": "CATAP",
}

PROJECTILES_CONFIG: dict[str, tuple[str, float, float, bool]] = {
    "trebuchet": ("TREBU_P", 0.3, 4.22, False),
    "Archer_Cavalerie_Lourde": ("ARROW", 0.5, 0.8, True),
}