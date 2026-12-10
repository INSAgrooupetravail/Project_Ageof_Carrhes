#!/bin/bash

# Fonction pour créer le miroir d'un dossier vers un autre
# Arguments : $1 = Dossier source, $2 = Dossier destination, $3 = Index de départ
mirror_folder() {
    src_dir="$1"
    dest_dir="$2"
    start_index=$3

    # Création du dossier de destination s'il n'existe pas
    mkdir -p "$dest_dir"

    # Vérification que le dossier source existe
    if [ ! -d "$src_dir" ]; then
        echo "Erreur : Le dossier $src_dir n'existe pas."
        return
    fi

    # Parcours des images PNG triées par nom
    # On utilise un compteur pour renuméroter les frames correctement
    counter=$start_index
    for img in $(ls "$src_dir"/*.png | sort); do
        # Extraction de l'extension (avec ou sans 'd')
        filename=$(basename "$img")
        
        # Déterminer le suffixe (soit ".png" soit "d.png")
        if [[ "$filename" == *d.png ]]; then
            suffix="d.png"
        else
            suffix=".png"
        fi

        # Formatage du nouveau numéro sur 4 chiffres (ex: 0015)
        new_num=$(printf "%04d" $counter)
        new_filename="8062_${new_num}${suffix}"
        
        # Inversion horizontale (flop) via ImageMagick
        convert "$img" -flop "$dest_dir/$new_filename"
        
        echo "Généré : $dest_dir/$new_filename (miroir de $src_dir/$filename)"
        
        ((counter++))
    done
}

# --- Logique de symétrie selon votre schéma ---
# Le Nord-Ouest (NO) est le miroir du Nord-Est (NE)
# L'Ouest (OO) est le miroir de l'Est (EE)
# Le Sud-Ouest (SO) est le miroir du Sud-Est (SE)

# Définition des index de départ pour continuer votre numérotation existante
# Actuellement ça finit à 0014 dans NN. On continue logiquement :
# NO commencera à 15, OO à 18, SO à 21.

echo "Génération des textures de base..."
mirror_folder "LEGIO_ANE" "LEGIO_ANO" 61
mirror_folder "LEGIO_AEE" "LEGIO_AOO" 71
mirror_folder "LEGIO_ASE" "LEGIO_ASO" 81

echo "FIN"
