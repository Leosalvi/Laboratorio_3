"""Misure sulle righe spettrali e interpretazione musicale della parte B."""

import csv

import numpy as np
from scipy.signal import find_peaks


NOTE = ["Do", "Do♯", "Re", "Re♯", "Mi", "Fa", "Fa♯", "Sol", "Sol♯", "La", "La♯", "Si"]


def trova_picchi(f, P):
    # Scarto la continua e tengo massimi distanti almeno 10 Hz. La soglia
    # dell'1% in potenza equivale a −20 dB rispetto al massimo oscillante.
    df = f[1]
    k, _ = find_peaks(P, height=0.01 * P[1:].max(), distance=10 / df)
    return k[np.argsort(-P[k])]  # dal più al meno intenso


def larghezza(P, k, df):
    """FWHM in Hz. Interpolo i due attraversamenti di P[k]/2."""
    meta = P[k] / 2
    i = j = k
    while i > 0 and P[i] > meta:
        i -= 1
    while j < len(P) - 1 and P[j] > meta:
        j += 1
    if P[i] > meta or P[j] > meta:
        return np.nan  # manca uno dei due attraversamenti
    sinistra = i + (meta - P[i]) / (P[i+1] - P[i])
    destra = j - (meta - P[j]) / (P[j-1] - P[j])
    return (destra - sinistra) * df


def midi(freq):
    # Nel temperamento equabile un'ottava (frequenza doppia) vale 12 semitoni.
    return round(69 + 12 * np.log2(freq / 440))


def nota(freq):
    m = midi(freq)
    return NOTE[m % 12] + str(m // 12 - 1)


def interpreta(frequenze):
    # Per gli esempi di chitarra cerco possibili fondamentali tra 70 e 350 Hz.
    # Un multiplo intero (entro il 2%) può essere un'armonica della stessa
    # corda. In particolare il massimo dello spettro può essere un'armonica.
    basi = []
    for f in sorted(frequenze):
        if 70 <= f <= 350:
            armonica = any(abs(f - round(f/b) * b) < 0.02*f for b in basi)
            if not armonica:
                basi.append(f)

    suoni = {midi(b) % 12 for b in basi}
    if not basi:
        return "Nessuna fondamentale evidente nella banda scelta"
    elenco = ", ".join(f"{nota(b)} ({b:.2f} Hz)" for b in basi)
    if len(suoni) == 1:
        return f"{elenco} — nota singola plausibile"

    # Gli intervalli sono contati in semitoni, indipendentemente dall'ottava.
    accordi = [({0, 4, 7}, "maggiore"), ({0, 3, 7}, "minore"), ({0, 7}, "senza terza (quinta)")]
    for tonica in suoni:
        intervalli = {(s - tonica) % 12 for s in suoni}
        for modello, tipo in accordi:
            if intervalli == modello:
                basso = NOTE[midi(basi[0]) % 12]
                return f"{elenco} — possibile {NOTE[tonica]} {tipo}, {basso} al basso"
    return f"{elenco} — accordo incerto"


def tabella_picchi(file, k_picchi, f, P):
    with file.open("w", encoding="utf-8", newline="") as tabella:
        righe = csv.writer(tabella)
        righe.writerow(["k", "f_Hz", "potenza_ua2", "FWHM_Hz", "nota_vicina", "f_nota_Hz", "cent"])
        for k in k_picchi:
            riferimento = 440 * 2**((midi(f[k]) - 69) / 12)
            cent = 1200 * np.log2(f[k] / riferimento)
            righe.writerow([k, f"{f[k]:.5f}", f"{P[k]:.7g}", f"{larghezza(P,k,f[1]):.5f}",
                            nota(f[k]), f"{riferimento:.3f}", f"{cent:.2f}"])
