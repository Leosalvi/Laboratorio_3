"""Parte A. Riconoscimento e filtraggio delle tre forme d'onda."""

import numpy as np

from fourier import analisi, inversa, pesi
from grafici import grafici_base, confronto_a


def identifica(f, C):
    # In questi tre segnali la riga più intensa è la fondamentale utile.
    k0 = 1 + np.argmax(abs(C[1:]))
    # Per una quadra simmetrica A_h/A_1 = 1/h, per una triangolare = 1/h²
    # (h dispari). Una sinusoide pura non ha armoniche di ordine superiore.
    rapporti = abs(C[[3 * k0, 5 * k0]] / C[k0])
    if np.allclose(rapporti, [1/3, 1/5], atol=0.01):
        forma = "quadra"
    elif np.allclose(rapporti, [1/9, 1/25], atol=0.01):
        forma = "triangolare"
    else:
        forma = "sinusoidale"

    # Cerco la riga più forte estranea alla sequenza f0, 3f0, 5f0, ...
    # Per data1 interpreto la riga più debole come disturbo di rete a 50 Hz.
    candidati = abs(C).copy()
    candidati[0] = 0
    candidati[k0::2 * k0] = 0
    rumore = np.argmax(candidati)
    return forma, f[k0], rapporti, rumore


def sintesi_a(x, fs, f_rumore, coeff_rumore):
    """Ricostruzione esplicita di tutti i campioni in blocchi da 0,1 s."""
    # Una somma diretta su 441000 campioni richiederebbe ~10^11 termini.
    # A 50, 1000 e 10 Hz ogni blocco contiene un numero INTERO di periodi
    # del disturbo. Inizia quindi sempre alla stessa fase della sinusoide.
    M = fs // 10
    k = round(f_rumore * M / fs)
    assert np.isclose(k * fs / M, f_rumore)
    blocchi = x.reshape(-1, M)
    B = np.fft.rfft(blocchi, axis=1, norm="forward")
    # Sottraggo lo stesso coefficiente globale in ogni blocco. Azzerare
    # B[:, k] eliminerebbe anche le variazioni locali a quella frequenza.
    B[:, k] -= coeff_rumore

    # Una riga di B per blocco, una riga di theta per frequenza.
    # Il prodotto matriciale @ somma su k per tutti i campioni n in una volta.
    theta = (2 * np.pi / M) * np.outer(np.arange(M//2 + 1), np.arange(M))
    B *= pesi(M)
    risultato = B.real @ np.cos(theta) - B.imag @ np.sin(theta)
    return risultato.ravel()


def esegui(file, cartella):
    fs = 44100
    t_file, x = np.loadtxt(file, unpack=True)
    N = len(x)
    # La prima colonna del TXT è arrotondata. Ricreo la griglia uniforme.
    t = np.arange(N) / fs
    np.testing.assert_allclose(t_file, t, atol=5.1e-6, rtol=0)

    f, C, P = analisi(x, fs)
    forma, f0, rapporti, k = identifica(f, C)
    originale = inversa(C, N)
    np.testing.assert_allclose(originale, x, atol=1e-12)

    # Una sola riga della rFFT rappresenta sia +f_rumore sia −f_rumore.
    filtrati = C.copy()
    filtrati[k] = 0
    pulito = inversa(filtrati, N)
    diretto = sintesi_a(x, fs, f[k], C[k])
    np.testing.assert_allclose(diretto, pulito, atol=1e-10, rtol=0)

    # La somma ideale si ripete quando entrambe le oscillazioni hanno
    # completato un numero intero di cicli. Calcolo il MCD degli indici.
    f_somma = np.gcd(round(f0 / f[1]), k) * f[1]
    misure = (
        f"Onda utile {forma}, f0 = {f0:g} Hz, T0 = {1000/f0:.5g} ms\n"
        f"Fondamentale della somma ideale con il disturbo = {f_somma:g} Hz\n"
        f"N = {N}, fs = {fs} Hz, durata = {N/fs:g} s, Δf = {f[1]:g} Hz\n"
        f"A3/A1 = {rapporti[0]:.6g}, A5/A1 = {rapporti[1]:.6g}\n"
        f"Disturbo rimosso a {f[k]:g} Hz, ampiezza = {2*abs(C[k]):.6g} u.a., "
        f"fase rispetto al coseno = {np.angle(C[k]):.5g} rad\n"
        f"Potenza media prima e dopo = {P.sum():.7g} e {np.mean(pulito**2):.7g} u.a.²\n"
        f"Errore massimo IFFT originale = {np.max(abs(originale - x)):.3g}\n"
        f"Scarto massimo IFFT e somma diretta = {np.max(abs(pulito - diretto)):.3g}\n"
    )
    print(misure)
    (cartella / "misure.txt").write_text(misure, encoding="utf-8")
    np.savetxt(cartella / "sintesi.txt.gz", np.column_stack((t, originale, pulito, diretto)),
               header="tempo_s  originale_IFFT  filtrato_IFFT  filtrato_seni_coseni", fmt="%.12g")
    grafici_base(cartella, x, fs, f, C, P, [k], "Disturbo")
    confronto_a(cartella, t, x, pulito, diretto, forma, f0, f[k])
