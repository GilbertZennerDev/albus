"""Schreibt lang/errors/{fr,es,pt}.json: deutsche Vorlage -> Übersetzung (Platzhalter {0}, {1} ... bleiben).
Reihenfolge = Ausgabe von tools/extract_errors.py. Neue Fehlermeldung im Kern? Dann hier eine Zeile ergänzen;
tests/test_lang_errors.py schlägt sonst fehl. Übersetzungen nicht von Muttersprachlern geprüft. [vorläufig]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from extract_errors import extract, ROOT  # noqa: E402

# (fr, es, pt) - gleiche Reihenfolge wie extract()
T = [
    ("'{0}' est {1} et le reste : {2} ne convient pas", "'{0}' es {1} y lo seguirá siendo: {2} no encaja", "'{0}' é {1} e continua a ser: {2} não serve"),
    ("il manque le point de départ dans le niveau (N, E, S ou W)", "falta el punto de partida en el nivel (N, E, S u W)", "falta o ponto de partida no nível (N, E, S ou W)"),
    ("la voiture connaît F, B, L, R et S, pas '{0}'", "el coche conoce F, B, L, R y S, no '{0}'", "o carro conhece F, B, L, R e S, não '{0}'"),
    ("send sans connect : d'abord connect \"COM3\" ou connect \"192.168.4.1:8080\"", "send sin connect: primero connect \"COM3\" o connect \"192.168.4.1:8080\"", "send sem connect: primeiro connect \"COM3\" ou connect \"192.168.4.1:8080\""),
    ("wait prend des secondes entre 0 et 3600, pas '{0}'", "wait toma segundos entre 0 y 3600, no '{0}'", "wait aceita segundos entre 0 e 3600, não '{0}'"),
    ("fetch veut une adresse avec http:// ou https://, pas '{0}'", "fetch necesita una dirección con http:// o https://, no '{0}'", "fetch precisa de um endereço com http:// ou https://, não '{0}'"),
    ("text_of veut un thing avec des nombres", "text_of necesita un thing con números", "text_of precisa de um thing com números"),
    ("text_of {0} à {1} n'existe pas (le thing a {2} items)", "text_of {0} a {1} no existe (el thing tiene {2} items)", "text_of {0} a {1} não existe (o thing tem {2} items)"),
    ("expect ne marche que sous la forme 'expect X equal Y' (ou lt / mt à la place de equal)", "expect solo funciona como 'expect X equal Y' (o lt / mt en lugar de equal)", "expect só funciona como 'expect X equal Y' (ou lt / mt em vez de equal)"),
    ("attendu {0} {1}, reçu {2}", "se esperaba {0} {1}, llegó {2}", "esperado {0} {1}, veio {2}"),
    ("for veut un nombre, pas '{0}'", "for necesita un número, no '{0}'", "for precisa de um número, não '{0}'"),
    ("'{0}' n'est pas un thing (seul un thing a des items)", "'{0}' no es un thing (solo un thing tiene items)", "'{0}' não é um thing (só um thing tem items)"),
    ("l'item {0} n'existe pas dans {1} (il a {2}, compté à partir de 0)", "el item {0} no existe en {1} (tiene {2}, contando desde 0)", "o item {0} não existe em {1} (tem {2}, contando a partir de 0)"),
    ("'{0}' n'a pas de case '{1}' (ce n'est pas un thing)", "'{0}' no tiene casilla '{1}' (no es un thing)", "'{0}' não tem a casa '{1}' (não é um thing)"),
    ("'{0}' est un thing avec {1} entrées : dis laquelle, par exemple 'save {2} to item 0 of {3}'", "'{0}' es un thing con {1} entradas: di cuál, por ejemplo 'save {2} to item 0 of {3}'", "'{0}' é um thing com {1} entradas: diz qual, por exemplo 'save {2} to item 0 of {3}'"),
    ("un thing n'a pas de type : seulement 'init thing X' ou 'init thing X as list with a, b, c'", "un thing no tiene tipo: solo 'init thing X' o 'init thing X as list with a, b, c'", "um thing não tem tipo: só 'init thing X' ou 'init thing X as list with a, b, c'"),
    ("sqrt d'un nombre négatif est impossible", "sqrt de un número negativo no es posible", "sqrt de um número negativo não é possível"),
    ("le dossier '{0}' n'existe pas", "la carpeta '{0}' no existe", "a pasta '{0}' não existe"),
    ("aucun niveau chargé (d'abord : load_level \"fichier\")", "ningún nivel cargado (primero: load_level \"archivo\")", "nenhum nível carregado (primeiro: load_level \"ficheiro\")"),
    ("pas de fenêtre possible (pygame manque : pip install pygame)", "no es posible abrir ventana (falta pygame: pip install pygame)", "não é possível abrir janela (falta pygame: pip install pygame)"),
    ("set_cookie : le nom '{0}' n'est pas permis (seulement lettres, chiffres, _ et -)", "set_cookie: el nombre '{0}' no está permitido (solo letras, números, _ y -)", "set_cookie: o nome '{0}' não é permitido (só letras, números, _ e -)"),
    ("appelle d'abord db_open \"app.db\"", "llama primero a db_open \"app.db\"", "chama primeiro db_open \"app.db\""),
    ("seules les pages propres (\"/chemin\") sont permises, pas '{0}'", "solo se permiten páginas propias (\"/ruta\"), no '{0}'", "só são permitidas páginas próprias (\"/caminho\"), não '{0}'"),
    ("share : le dossier '{0}' n'existe pas", "share: la carpeta '{0}' no existe", "share: a pasta '{0}' não existe"),
    ("serve veut un numéro de port de 0 à 65535, pas '{0}'", "serve necesita un número de puerto de 0 a 65535, no '{0}'", "serve precisa de um número de porta de 0 a 65535, não '{0}'"),
    ("un texte sur plusieurs lignes n'est jamais refermé", "un texto de varias líneas nunca se cierra", "um texto de várias linhas nunca é fechado"),
    ("connect '{0}' ne marche pas : {1}", "connect '{0}' no funciona: {1}", "connect '{0}' não funciona: {1}"),
    ("send ne marche pas : {0}", "send no funciona: {0}", "send não funciona: {0}"),
    ("fetch : {0} injoignable ({1})", "fetch: {0} no se puede alcanzar ({1})", "fetch: {0} inalcançável ({1})"),
    ("run_command : '{0}' n'était pas terminé après 30 secondes", "run_command: '{0}' no terminó tras 30 segundos", "run_command: '{0}' não terminou após 30 segundos"),
    ("numbers_of veut des nombres entiers : '{0}'", "numbers_of necesita números enteros: '{0}'", "numbers_of precisa de números inteiros: '{0}'"),
    ("text_of veut des nombres de 0 à 255", "text_of necesita números de 0 a 255", "text_of precisa de números de 0 a 255"),
    ("un texte avec \" n'est jamais refermé (\\\" écrit un \" dans le texte) : {0}", "un texto con \" nunca se cierra (\\\" escribe un \" en el texto): {0}", "um texto com \" nunca é fechado (\\\" escreve um \" no texto): {0}"),
    ("je ne connais pas '{0}'", "no conozco '{0}'", "não conheço '{0}'"),
    ("le fichier '{0}' n'existe pas", "el archivo '{0}' no existe", "o ficheiro '{0}' não existe"),
    ("il manque quelque chose dans cette ligne : {0}", "falta algo en esta línea: {0}", "falta algo nesta linha: {0}"),
    ("cancel doit être dans une fonction", "cancel debe estar dentro de una función", "cancel tem de estar numa função"),
    ("for veut 'for N with NAME:'", "for necesita 'for N with NAME:'", "for precisa de 'for N with NAME:'"),
    ("'{0}' n'est pas un thing, il n'a pas de cases", "'{0}' no es un thing, no tiene casillas", "'{0}' não é um thing, não tem casas"),
    ("{0} : '{1}' est un ref et veut une variable, pas une valeur", "{0}: '{1}' es un ref y necesita una variable, no un valor", "{0}: '{1}' é um ref e precisa de uma variável, não de um valor"),
    ("après 'as such' j'attends 'as NAME: \"Texte\"', pas '{0}'", "después de 'as such' espero 'as NAME: \"Texto\"', no '{0}'", "depois de 'as such' espero 'as NAME: \"Texto\"', não '{0}'"),
    ("json_from : ce n'est pas du JSON valide ({0})", "json_from: esto no es un JSON válido ({0})", "json_from: isto não é um JSON válido ({0})"),
    ("on path \"{0}\" pointe vers \"{1}\", qui n'existe pas", "on path \"{0}\" apunta a \"{1}\", que no existe", "on path \"{0}\" aponta para \"{1}\", que não existe"),
    ("le fichier '{0}' n'existe pas ({1})", "el archivo '{0}' no existe ({1})", "o ficheiro '{0}' não existe ({1})"),
    ("'{0}' n'est pas un nom de paquet (permis : lettres, chiffres, _ et -)", "'{0}' no es un nombre de paquete (permitido: letras, cifras, _ y -)", "'{0}' não é um nome de pacote (permitido: letras, algarismos, _ e -)"),
    ("le paquet ou la bibliothèque '{0}' n'existe pas (cherché : albus_packages, {1}, lib)", "el paquete o la biblioteca '{0}' no existe (buscado en: albus_packages, {1}, lib)", "o pacote ou a biblioteca '{0}' não existe (procurado em: albus_packages, {1}, lib)"),
    ("je ne connais pas '{0}'. Tu voulais dire '{1}' ?: {2}", "no conozco '{0}'. ¿Querías decir '{1}'?: {2}", "não conheço '{0}'. Querias dizer '{1}'?: {2}"),
    ("pour un câble (COM/tty) il manque pyserial : pip install pyserial", "para un cable (COM/tty) falta pyserial: pip install pyserial", "para um cabo (COM/tty) falta pyserial: pip install pyserial"),
    ("loop veut 'loop LIMITE with NAME:'", "loop necesita 'loop LÍMITE with NAME:'", "loop precisa de 'loop LIMITE with NAME:'"),
    ("for each parcourt un texte, un thing ou une collection, pas '{0}'", "for each recorre un texto, un thing o una colección, no '{0}'", "for each percorre um texto, um thing ou uma coleção, não '{0}'"),
    ("après 'copy of {0}' j'attends 'with', pas '{1}'", "después de 'copy of {0}' espero 'with', no '{1}'", "depois de 'copy of {0}' espero 'with', não '{1}'"),
    ("dans 'with' j'attends 'NAME = VALEUR', pas '{0}'", "en 'with' espero 'NAME = VALOR', no '{0}'", "em 'with' espero 'NAME = VALOR', não '{0}'"),
    ("line {0} n'existe pas dans {1} (il a {2}, compté à partir de 0)", "line {0} no existe en {1} (tiene {2}, contando desde 0)", "line {0} não existe em {1} (tem {2}, contando a partir de 0)"),
    ("break doit être dans une boucle (for each / loop until)", "break debe estar dentro de un bucle (for each / loop until)", "break tem de estar num ciclo (for each / loop until)"),
    ("je ne connais pas la langue '{0}' (disponibles : {1})", "no conozco el idioma '{0}' (disponibles: {1})", "não conheço a língua '{0}' (disponíveis: {1})"),
]
LINE = {"fr": "Ligne", "es": "Línea", "pt": "Linha"}

if __name__ == "__main__":
    keys = list(extract())
    assert len(keys) == len(T), (len(keys), len(T))
    out = os.path.join(ROOT, "lang", "errors")
    os.makedirs(out, exist_ok=True)
    for i, code in enumerate(("fr", "es", "pt")):
        data = {"line": LINE[code], "messages": {k: T[n][i] for n, k in enumerate(keys)}}
        with open(os.path.join(out, code + ".json"), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=1)
        print("geschrieben:", code, len(keys))
