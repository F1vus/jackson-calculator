"""Otwarta sieć kolejkowa Jacksona (każdy węzeł to system M/M/m, FIFO)."""
from dataclasses import dataclass

import numpy as np


@dataclass
class JacksonResult:
    stable: bool              # czy cała sieć jest stabilna
    arrival: np.ndarray       # lambda_i - całkowity napływ
    utilization: np.ndarray   # rho_i = lambda_i / (m_i * mu_i)
    queue_length: np.ndarray  # Lq_i - średnia liczba w kolejce
    node_length: np.ndarray   # L_i  - średnia liczba w węźle
    wait_time: np.ndarray     # Wq_i - średni czas oczekiwania (na jedną wizytę)
    node_time: np.ndarray     # W_i  - średni czas przebywania (na jedną wizytę)
    total_length: float       # L - średnia liczba zgłoszeń w sieci
    total_time: float         # T - średni czas przebywania w sieci


class JacksonSystem:
    def __init__(self, node_count: int,
                 intensity_application: list,
                 service_intensity: list,
                 probability_matrix,
                 num_service_chan: list):
        self.node_count = int(node_count)
        self.intensity_application = np.array(intensity_application, dtype=float)
        self.service_intensity = np.array(service_intensity, dtype=float)
        self.probability_matrix = np.array(probability_matrix, dtype=float)
        self.num_service_chan = self._check_channels(num_service_chan)
        self._validate()
        # lambda nie zależy od liczby kanałów, więc liczymy ją tylko raz
        self.all_net_intens = self.solve_motion_jackson_net()

    # ---------- walidacja danych ----------
    def _check_channels(self, channels) -> np.ndarray:
        m = np.array(channels, dtype=float)
        if m.shape != (self.node_count,):
            raise ValueError("Liczba kanałów musi być podana dla każdego węzła.")
        if not np.all(np.isfinite(m)) or np.any(m < 1) or np.any(m != np.round(m)):
            raise ValueError("Liczba kanałów musi być liczbą całkowitą >= 1.")
        return m.astype(int)

    def _validate(self):
        n = self.node_count
        g, mu, P = self.intensity_application, self.service_intensity, self.probability_matrix
        if n < 1:
            raise ValueError("Sieć musi mieć co najmniej jeden węzeł.")
        if g.shape != (n,) or mu.shape != (n,) or P.shape != (n, n):
            raise ValueError("Wymiary danych nie zgadzają się z liczbą węzłów.")
        if not all(np.all(np.isfinite(x)) for x in (g, mu, P)):
            raise ValueError("Wszystkie dane muszą być skończonymi liczbami.")
        if np.any(g < 0) or g.sum() <= 0:
            raise ValueError("Napływ zewnętrzny: wartości >= 0 i przynajmniej jedna > 0.")
        if np.any(mu <= 0):
            raise ValueError("Intensywności obsługi muszą być > 0.")
        if np.any(P < 0) or np.any(P > 1):
            raise ValueError("Prawdopodobieństwa muszą należeć do przedziału [0, 1].")
        if np.any(P.sum(axis=1) > 1 + 1e-9):
            raise ValueError("Suma każdego wiersza macierzy przejść nie może przekraczać 1.")
        # sieć otwarta: z każdego węzła da się w końcu wyjść
        if np.max(np.abs(np.linalg.eigvals(P))) >= 1 - 1e-9:
            raise ValueError("Sieć nie jest otwarta: zgłoszenia mogą krążyć w niej bez końca.")

    # ---------- obliczenia ----------
    def solve_motion_jackson_net(self) -> np.ndarray:
        """Równanie ruchu: lambda = gamma + P^T * lambda."""
        A = np.eye(self.node_count) - self.probability_matrix.T
        x = np.linalg.solve(A, self.intensity_application)
        return np.maximum(x, 0.0)  # usuwa błędy zaokrągleń typu -1e-17

    def check_if_net_is_stable(self, channels=None) -> bool:
        m = self.num_service_chan if channels is None else self._check_channels(channels)
        return bool(np.all(self.all_net_intens / (m * self.service_intensity) < 1 - 1e-12))

    @staticmethod
    def _erlang_c(a: float, m: int) -> float:
        """Prawdopodobieństwo czekania (wzór Erlanga C), liczone rekurencyjnie
        przez Erlanga B - bez silni, więc działa też dla dużych m."""
        b = 1.0
        for k in range(1, m + 1):
            b = a * b / (k + a * b)
        rho = a / m
        return b / (1 - rho * (1 - b))

    def solve(self, channels=None) -> JacksonResult:
        """Liczy charakterystyki. `channels` pozwala sprawdzić inną konfigurację
        (np. z modułu optymalizacji) bez tworzenia nowego obiektu."""
        m = self.num_service_chan if channels is None else self._check_channels(channels)
        lam, mu = self.all_net_intens, self.service_intensity
        rho = lam / (m * mu)

        # węzeł przeciążony: kolejka rośnie bez ograniczeń (inf)
        Lq, L, Wq, W = (np.full(self.node_count, np.inf) for _ in range(4))
        for i in range(self.node_count):
            if rho[i] >= 1 - 1e-12:
                continue
            a = lam[i] / mu[i]
            Lq[i] = self._erlang_c(a, int(m[i])) * rho[i] / (1 - rho[i])
            L[i] = Lq[i] + a
            Wq[i] = Lq[i] / lam[i] if lam[i] > 0 else 0.0
            W[i] = Wq[i] + 1 / mu[i] if lam[i] > 0 else 0.0

        total_L = float(L.sum())
        total_T = total_L / float(self.intensity_application.sum())  # prawo Little'a
        return JacksonResult(self.check_if_net_is_stable(m), lam, rho, Lq, L, Wq, W,
                             total_L, total_T)