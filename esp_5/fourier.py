"""Analisi e sintesi con la convenzione di Analisi_Segnali, pp. 83-84."""

import numpy as np


def pesi(N):
    """Numero di frequenze rappresentate da ciascun coefficiente della rFFT."""
    w = np.full(N // 2 + 1, 2.0)
    w[0] = 1  # La componente continua non ha una compagna a frequenza negativa.
    if N % 2 == 0:
        w[-1] = 1  # Anche la frequenza di Nyquist compare una sola volta.
    return w


def analisi(x, fs):
    N = len(x)
    f = np.fft.rfftfreq(N, d=1 / fs)  # f[k] = k fs/N, in Hz
    C = np.fft.rfft(x, norm="forward")  # il fattore 1/N è nella trasformata diretta
    P = pesi(N) * abs(C)**2

    # Parseval. La somma delle potenze delle righe dà il quadrato del valore RMS.
    np.testing.assert_allclose(P.sum(), np.mean(x**2), rtol=1e-10)
    return f, C, P


def inversa(C, N):
    # Per N dispari la lunghezza non si può dedurre dal solo numero di righe.
    return np.fft.irfft(C, n=N, norm="forward")


def seni_coseni(C, N):
    """Somma esplicita della serie, senza usare la FFT inversa."""
    n = np.arange(N)
    x = np.zeros(N)
    w = pesi(N)
    # Se C[k] = a + ib, la parte reale di C[k] exp(iθ) è a cosθ − b sinθ.
    # Le coppie coniugate danno due volte questo contributo reale.
    for k in np.flatnonzero(C):
        theta = (2 * np.pi * k / N) * n
        x += w[k] * (C[k].real * np.cos(theta) - C[k].imag * np.sin(theta))
    return x
