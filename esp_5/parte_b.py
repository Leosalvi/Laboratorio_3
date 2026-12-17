"""Parte B. File audio, picchi, sintesi e separazione degli strumenti."""

import wave

import numpy as np
from scipy.io import wavfile

from fourier import analisi, inversa, pesi, seni_coseni
from grafici import grafici_base, confronto_b, strumenti
from picchi import trova_picchi, interpreta, larghezza, tabella_picchi


def leggi_e_copia(file, copia):
    # I WAV del corso sono PCM a 16 o 24 bit. Copio l'array di byte per non
    # cambiare la risoluzione e conservo entrambi i canali e la frequenza.
    with wave.open(str(file), "rb") as ingresso:
        parametri = ingresso.getparams()
        dati = np.frombuffer(ingresso.readframes(parametri.nframes), dtype=np.uint8)
    with wave.open(str(copia), "wb") as uscita:
        uscita.setparams(parametri)
        uscita.writeframes(dati.tobytes())

    # SciPy rappresenta i 24 bit nei bit più significativi di un intero a 32.
    # Dividendo per il fondo scala ottengo ampiezze nell'intervallo [-1, 1).
    fs, campioni = wavfile.read(copia)
    fondo_scala = 2 ** (8 * campioni.itemsize - 1)
    return fs, campioni.astype(float) / fondo_scala


def salva_audio(file, fs, x):
    # WAV in virgola mobile. Non normalizzo le tracce separatamente, così
    # rimangono confrontabili i volumi prima e dopo il filtro.
    wavfile.write(file, fs, x.astype(np.float32))


def maschera(C, centri, lati):
    filtrati = np.zeros_like(C)
    for k in centri:
        inizio = max(0, k - lati)
        fine = k + lati + 1
        filtrati[inizio:fine] = C[inizio:fine]
    return filtrati


def confronta_filtri(cartella, fs, N, C, P, picchi):
    # I picchi scelti da trova_picchi sono già in ordine di potenza decrescente.
    casi = [
        ("01_massimo", picchi[:1], 0),
        ("02_due_massimi", picchi[:2], 0),
        ("03_centrali", picchi, 0),
        ("04_lati_1", picchi, 1),
        ("05_lati_2", picchi, 2),
    ]
    misure = []
    percentuali = []
    for nome, centri, lati in casi:
        filtrati = maschera(C, centri, lati)
        y = inversa(filtrati, N)
        z = seni_coseni(filtrati, N)
        np.testing.assert_allclose(y, z, atol=1e-9, rtol=0)
        salva_audio(cartella / f"{nome}_ifft.wav", fs, y)
        salva_audio(cartella / f"{nome}_seni_coseni.wav", fs, z)

        frazione = np.mean(y**2) / P.sum()
        percentuali.append(100 * frazione)
        scarto = np.max(abs(y - z))
        misure.append(f"{nome}   {np.count_nonzero(filtrati)} righe, "
                      f"{100*frazione:.3f}% della potenza, scarto massimo = {scarto:.3g}")
    k = picchi[0]
    confronto_b(cartella, fs/N, k, P, larghezza(P, k, fs/N), percentuali)
    return misure


def separa(cartella, fs, stereo, f, L):
    # B3. Il basso è comune ai due canali, lo strumento acuto è più forte
    # a destra. Nel modello L = G + A, R = G + r A, la differenza cancella G.
    N = len(stereo)
    R = np.fft.rfft(stereo[:, 1], norm="forward")
    D = R - L
    # Nella banda dove domina lo strumento acuto stimo A = a D. Impongo
    # d/da Σ |L - aD|² = 0 per ottenere il coefficiente reale a = 1/(r-1).
    banda = (f >= 1200) & (f <= 4000)
    a = np.vdot(D[banda], L[banda]).real / np.sum(abs(D[banda])**2)
    A = a * D
    G = L - A
    acuto = inversa(A, N)
    grave = inversa(G, N)
    np.testing.assert_allclose(grave + acuto, stereo[:, 0], atol=1e-10, rtol=0)
    salva_audio(cartella / "grave.wav", fs, grave)
    salva_audio(cartella / "acuto.wav", fs, acuto)
    strumenti(cartella, grave, acuto, fs)

    # Per confronto, due maschere binarie complementari assegnano ogni riga
    # del canale sinistro al solo strumento che vi contribuisce di più.
    prevale_grave = abs(G) >= abs(A)
    salva_audio(cartella / "maschera_grave.wav", fs, inversa(L * prevale_grave, N))
    salva_audio(cartella / "maschera_acuto.wav", fs, inversa(L * ~prevale_grave, N))

    # Il baricentro spettrale indica in quale regione si concentra la potenza.
    centro_grave = np.average(f, weights=pesi(N) * abs(G)**2)
    centro_acuto = np.average(f, weights=pesi(N) * abs(A)**2)
    return [
        f"Fattore a = {a:.6f}, rapporto destro/sinistro dello strumento acuto ≈ {1+1/a:.4f}",
        f"Baricentri di potenza grave e acuto ≈ {centro_grave:.1f} e {centro_acuto:.1f} Hz",
        f"Scarto massimo fra la somma e il canale sinistro = {np.max(abs(grave+acuto-stereo[:, 0])):.3g}",
    ]


def esegui(file, cartella, parte):
    fs, stereo = leggi_e_copia(file, cartella / "copia.wav")
    x = stereo[:, 0]  # la consegna chiede la forma d'onda di un solo canale
    f, C, P = analisi(x, fs)
    picchi = trova_picchi(f, P)
    tabella_picchi(cartella / "picchi.csv", picchi, f, P)
    grafici_base(cartella, x, fs, f, C, P, picchi)
    misure = [
        f"N = {len(x)}, fs = {fs} Hz, durata = {len(x)/fs:.4f} s, Δf = {f[1]:.5g} Hz",
        f"{len(picchi)} picchi, massimo oscillante a {f[picchi[0]]:.3f} Hz",
    ]
    if parte == "B1":
        misure.append(interpreta(f[picchi]))
    if parte in ("B1", "B2"):
        misure.extend(confronta_filtri(cartella, fs, len(x), C, P, picchi))
    else:
        misure.extend(separa(cartella, fs, stereo, f, C))

    testo = "\n".join(misure) + "\n"
    print(testo)
    (cartella / "misure.txt").write_text(testo, encoding="utf-8")
