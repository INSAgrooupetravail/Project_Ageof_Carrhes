from base_systeme.sauvegarder_log import sauvurg
enr=None
racine=None
def initialisationRE(prog,log):
    global enr,racine
    global compteur
    enr=log
    racine=prog
def raport_erreur(partie:str,nom_erreur:str,niveau_erreur:int):
    if (niveau_erreur==0): #dernier appel par prog avant le .quit
        erreur="réussite du programme"
        if enr is not None:
         enr.enregistrer_erreur_succes(erreur)
    elif (niveau_erreur==1):
        erreur="dans "+partie+" : "+nom_erreur+" niveau "+str(niveau_erreur)
        if enr is not None:
         enr.enregistrer_erreur_succes(erreur)
        if racine is not None:
         racine.quit_prog()
    elif (niveau_erreur==2):
        erreur="dans "+partie+" : "+nom_erreur+" niveau "+str(niveau_erreur)
        sauvurg(erreur)
        if racine is not None:
         racine.quit_prog()
    elif (niveau_erreur==3):
            erreur="dans "+partie+" : "+nom_erreur+" niveau "+str(niveau_erreur) 
            print(erreur)
    return 0
