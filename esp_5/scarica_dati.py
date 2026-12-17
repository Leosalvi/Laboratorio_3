"""Scarica i file mancanti dal sito del docente. I dati esistenti restano intatti."""

from pathlib import Path
from urllib.request import urlopen


BASE = Path(__file__).resolve().parent
DATI = BASE / "dati"
URL = "https://www.pg.infn.it/duranti/laboratoriodue/laboratorio_25-26/_slides/"
FILE = {
    "A": ["data1.txt", "data2.txt", "data3.txt"],
    "B1": ["diapason.wav", "pulita_semplice.wav", "pulita_media.wav",
           "pulita_difficile.wav", "distorta.wav"],
    "B2": ["pulita_pezzo.wav", "distorta_pezzo.wav"],
    "B3": ["primo.wav", "secondo.wav"],
}


def scarica():
    DATI.mkdir(exist_ok=True)
    for elenco in FILE.values():
        for nome in elenco:
            file = DATI / nome
            if not file.exists():
                print("Scarico", nome)
                with urlopen(URL + nome, timeout=90) as risposta:
                    contenuto = risposta.read()
                # Una pagina di errore HTML non deve diventare un file dati.
                if nome.endswith(".wav") and contenuto[8:12] != b"WAVE":
                    raise ValueError(f"{nome} non è un WAV")
                if nome.endswith(".txt") and len(contenuto.splitlines()) != 441000:
                    raise ValueError(f"{nome} non contiene 441000 campioni")
                file.write_bytes(contenuto)


if __name__ == "__main__":
    scarica()
