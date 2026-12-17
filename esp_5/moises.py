"""Avvia tutte le analisi o solo quelle indicate, ad esempio python moises.py A B1."""

import argparse

import parte_a
import parte_b
from scarica_dati import BASE, DATI, FILE


def main():
    parser = argparse.ArgumentParser(description="Esercitazione 5 – Moises")
    parser.add_argument("parti", nargs="*", help="A, B1, B2, B3. Senza argomenti esegue tutto.")
    parti = parser.parse_args().parti or list(FILE)
    for parte in parti:
        if parte not in FILE:
            parser.error(f"Parte sconosciuta {parte}. Scegli fra A, B1, B2 e B3.")
        for nome in FILE[parte]:
            file = DATI / nome
            if not file.exists():
                parser.error(f"Manca {file}. Esegui prima python scarica_dati.py")
            cartella = BASE / "risultati" / file.stem
            cartella.mkdir(parents=True, exist_ok=True)
            print(f"--- {parte}  |  {nome} ---", flush=True)
            if parte == "A":
                parte_a.esegui(file, cartella)
            else:
                parte_b.esegui(file, cartella, parte)


if __name__ == "__main__":
    main()
