import os
def sauvegarderl(log:list,sauvegarde,en_tete):
    tmp=sauvegarde+".tmp"
    try:
     with open(tmp, 'w',encoding="utf-8") as fichier:
        fichier.write(en_tete+'\n')
        for element in log:
           ligne=' '.join(str(sous_element) for sous_element in element)
           fichier.write(ligne +'\n')
     os.replace(tmp,sauvegarde)
     print('fichier crée',sauvegarde)
     partie:str="sauvegarder_log"
     erreur:str="sauvegarde_reussi"
     niveau:int=0
    except TypeError as e:
       print(e,":format invalide")
       partie:str="sauvegarder_log"
       erreur:str="format invalide probleme de type"
       niveau:int=2
    except PermissionError:
             print("Permission refusée.")
             partie:str="sauvegarder_log"
             erreur:str="permission refusée lors de la sauvegarde"
             niveau:int=2
    except OSError as e:
             print(e,": erreur système lors de la sauvegarde")
             partie:str="sauvegarder_log"
             erreur:str="erreur système lors de la sauvegarde"
             niveau:int=2
    if os.path.exists(tmp):
     try:
        os.remove(tmp)
     except OSError as e:
      if niveau==0:
        print(e,"erreur système lors de la suppression.")
        partie:str="sauvegarder_log"
        erreur:str="erreur système lors de la suppression"
        niveau:int=2
    return partie,erreur,niveau
# ne pas utiliser hors de enregistrer car ne verifie pas l'existence du dossier (existence déja vérifiée dans enregistrer log
def sauvurg(erreur:str):
  tmp="tmp.tmp"
  try:
       with open(tmp, 'w',encoding="utf-8") as fichier:
          fichier.write(erreur+'\n')
       return True
  except TypeError as e:
         print(e,": format invalide")
  except PermissionError:
         print("Permission refusée.")
  except OSError as e:
         print(e,": erreur système lors de la sauvegarde")
  if os.path.exists(tmp):
   try:
          os.remove("tmp.tmp")
   except OSError as e:
          print("erreur système lors de la suppression.")
  return False
def nettoyage_partiel(): #sera appellée manuellement éventuellement (ne supprime pas le dernier)
    dossier=os.path.dirname("logs/")
    i=1
    if dossier:
     try:
      if os.path.exists("tmp.tmp"):
       os.remove("tmp.tmp")
     except OSError as e:
              print("erreur système lors de la suppression.")
     try:
      sauvegarde='logs/'+'log'+str(i)+'.txt'
      while os.path.isfile(sauvegarde) is not False:
                i=i+1
                sauvegarde='logs/'+'log'+str(i)+'.txt'
      i=i-2
      while i>0:
          os.remove('logs/'+'log'+str(i)+'.txt')
          i=i-1
     except OSError as e:
              print("erreur système lors de la suppression.")
   
