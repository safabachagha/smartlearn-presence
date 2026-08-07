"""
Lissage temporel des métriques d'engagement — One Euro Filter.

Référence :
    Casiez, G., Roussel, N., & Vogel, D. (2012).
    '1€ Filter: A Simple Speed-based Low-pass Filter for Noisy Input
    in Interactive Systems'. Proceedings of CHI 2012, ACM.
    DOI: 10.1145/2207676.2208639

Justification du choix :
    - Adapte son coefficient de lissage à la vitesse du signal.
    - Élimine le bruit haute fréquence (jitter) sans introduire de lag.
    - Supérieur au moving average pour des signaux de tracking temps réel.
    - Standard industriel : Unity Engine, Leap Motion, systèmes Kinect.

Paramètres recommandés par les auteurs (Casiez et al. 2012) pour tracking
à fréquence variable (webcam ≈ 1 frame / 5s côté serveur) :
    freq      = 1.0   Hz  (1 sample / 5 secondes côté serveur)
    mincutoff = 0.004 Hz  (lissage fort pour données lentes)
    beta      = 0.02       (réactivité aux vrais changements)

Note sur freq :
    La fréquence d'analyse est ~0.2 Hz (1 frame / 5s), pas 30 Hz.
    Le One Euro Filter s'adapte dynamiquement via le timestamp réel,
    donc freq est une initialisation, pas une contrainte stricte.
"""

from __future__ import annotations

import logging
import math
import time
from typing import Optional, Tuple

logger = logging.getLogger(__name__)

# ─── Constantes One Euro Filter (Casiez et al. 2012) ─────────────────────────

# Fréquence nominale d'échantillonnage (1 frame toutes les 5s côté serveur)
OEF_FREQ:       float = 1.0    # Hz — fréquence d'initialisation

# Fréquence de coupure minimale (élimine le jitter basse fréquence)
OEF_MINCUTOFF:  float = 0.004  # Hz — recommandation auteurs CHI 2012

# Coefficient de vitesse (réactivité aux changements rapides)
OEF_BETA:       float = 0.02   # — recommandation auteurs CHI 2012

# Fréquence de coupure dérivée (dérivée du signal)
OEF_DCUTOFF:    float = 1.0    # Hz


# ─── Implémentation One Euro Filter ──────────────────────────────────────────

class _LowPassFilter:
    """
    Filtre passe-bas exponentiel (EMA).

    Composant interne du One Euro Filter.
    Référence : Casiez et al. 2012, Section 2.
    """

    def __init__(self) -> None:
        self._initialized = False
        self._value: float = 0.0

    def filter(self, x: float, alpha: float) -> float:
        """
        Applique le filtre passe-bas.

        Args:
            x     : Valeur brute à filtrer.
            alpha : Coefficient ∈ [0, 1]. 0=très lissé, 1=pas de lissage.

        Returns:
            Valeur filtrée.
        """
        if not self._initialized:
            self._initialized = True
            self._value = x
        else:
            self._value = alpha * x + (1.0 - alpha) * self._value
        return self._value

    def last(self) -> float:
        """Retourne la dernière valeur filtrée."""
        return self._value

    def reset(self) -> None:
        """Réinitialise le filtre."""
        self._initialized = False
        self._value = 0.0


class _OneEuroFilter:
    """
    One Euro Filter (Casiez et al. 2012).

    Filtre adaptatif temps réel qui ajuste son coefficient de lissage
    en fonction de la vitesse du signal.

    Formule (Casiez et al. 2012, Equation 1-4) :
        dx        = (x - x_prev) * freq
        cutoff    = mincutoff + beta * |dx_filtered|
        alpha     = 2πfc / (2πfc + freq)
        x_filtered = LPF(x, alpha)

    Args:
        freq      : Fréquence d'échantillonnage (Hz).
        mincutoff : Fréquence de coupure minimale (Hz).
        beta      : Coefficient de vitesse (réactivité).
        dcutoff   : Fréquence de coupure de la dérivée (Hz).
    """

    def __init__(
        self,
        freq:      float = OEF_FREQ,
        mincutoff: float = OEF_MINCUTOFF,
        beta:      float = OEF_BETA,
        dcutoff:   float = OEF_DCUTOFF,
    ) -> None:
        self._freq      = freq
        self._mincutoff = mincutoff
        self._beta      = beta
        self._dcutoff   = dcutoff
        self._x_filter  = _LowPassFilter()
        self._dx_filter = _LowPassFilter()
        self._last_time: Optional[float] = None

    def __call__(self, x: float, timestamp: float) -> float:
        """
        Filtre une nouvelle valeur.

        Args:
            x         : Valeur brute.
            timestamp : Timestamp Unix (secondes, time.monotonic() ou time.time()).

        Returns:
            Valeur lissée.
        """
        # Mise à jour de la fréquence réelle si possible
        if self._last_time is not None:
            dt = timestamp - self._last_time
            if dt > 0:
                self._freq = 1.0 / dt
        self._last_time = timestamp

        # Dérivée filtrée (vitesse du signal)
        dx_raw  = (x - self._x_filter.last()) * self._freq
        alpha_d = self._alpha(self._dcutoff)
        dx      = self._dx_filter.filter(dx_raw, alpha_d)

        # Fréquence de coupure adaptative (Equation 4, Casiez 2012)
        cutoff  = self._mincutoff + self._beta * abs(dx)
        alpha   = self._alpha(cutoff)

        return self._x_filter.filter(x, alpha)

    def _alpha(self, cutoff: float) -> float:
        """
        Calcule le coefficient alpha du filtre passe-bas.

        Formule : α = (2π·fc) / (2π·fc + freq)
        Casiez et al. 2012, Equation 3.

        Args:
            cutoff: Fréquence de coupure (Hz).

        Returns:
            Coefficient α ∈ [0, 1].
        """
        tau   = 1.0 / (2.0 * math.pi * cutoff)
        dt    = 1.0 / (self._freq if self._freq > 0 else 1.0)
        return 1.0 / (1.0 + tau / dt)

    def reset(self) -> None:
        """Réinitialise le filtre (nouveau sujet / nouvelle session)."""
        self._x_filter.reset()
        self._dx_filter.reset()
        self._last_time = None


# ─── Wrapper haut niveau ──────────────────────────────────────────────────────

class EngagementSmoother:
    """
    Lisseur des 3 métriques d'engagement via One Euro Filter.

    Maintient 3 filtres indépendants (presence, gaze, expression)
    et applique le lissage à chaque appel.

    Référence : Casiez, G., Roussel, N., & Vogel, D. (2012). '1€ Filter'.
    CHI 2012. Paramètres recommandés par les auteurs pour tracking à
    fréquence variable.

    Example:
        smoother = EngagementSmoother()
        p, g, e = smoother.update(0.9, 0.7, 0.6, time.monotonic())

        # Changer d'étudiant :
        smoother.reset()
    """

    def __init__(
        self,
        freq:      float = OEF_FREQ,
        mincutoff: float = OEF_MINCUTOFF,
        beta:      float = OEF_BETA,
    ) -> None:
        """
        Initialise les 3 filtres One Euro Filter.

        Args:
            freq      : Fréquence nominale (Hz). Défaut 1.0 Hz (1 frame/5s).
            mincutoff : Fréquence de coupure minimale. Défaut 0.004 Hz.
            beta      : Coefficient de vitesse. Défaut 0.02.
        """
        self._freq      = freq
        self._mincutoff = mincutoff
        self._beta      = beta

        self._f_presence:   _OneEuroFilter = _OneEuroFilter(freq, mincutoff, beta)
        self._f_gaze:       _OneEuroFilter = _OneEuroFilter(freq, mincutoff, beta)
        self._f_expression: _OneEuroFilter = _OneEuroFilter(freq, mincutoff, beta)

        logger.info(
            f"[Smoother] One Euro Filter initialise : "
            f"freq={freq} Hz, mincutoff={mincutoff} Hz, beta={beta}"
        )

    def update(
        self,
        presence:   float,
        gaze:       float,
        expression: float,
        timestamp:  Optional[float] = None,
    ) -> Tuple[float, float, float]:
        """
        Applique le lissage One Euro Filter sur les 3 métriques.

        Args:
            presence   : Score de présence brut [0.0, 1.0].
            gaze       : Score de regard brut [0.0, 1.0].
            expression : Score d'expression brut [0.0, 1.0].
            timestamp  : Timestamp Unix (secondes). Si None, utilise
                         time.monotonic() automatiquement.

        Returns:
            Tuple (presence_s, gaze_s, expression_s) lissés, chacun ∈ [0.0, 1.0].
        """
        ts = timestamp if timestamp is not None else time.monotonic()

        p_smooth = float(self._f_presence(
            max(0.0, min(1.0, presence)), ts
        ))
        g_smooth = float(self._f_gaze(
            max(0.0, min(1.0, gaze)), ts
        ))
        e_smooth = float(self._f_expression(
            max(0.0, min(1.0, expression)), ts
        ))

        logger.debug(
            f"[Smoother] raw=({presence:.3f},{gaze:.3f},{expression:.3f}) "
            f"-> smooth=({p_smooth:.3f},{g_smooth:.3f},{e_smooth:.3f})"
        )

        return (
            round(p_smooth, 4),
            round(g_smooth, 4),
            round(e_smooth, 4),
        )

    def reset(self) -> None:
        """
        Réinitialise les 3 filtres.

        Appeler obligatoirement lors d'un changement d'étudiant ou de
        nouvelle session pour éviter de lisser entre deux personnes.
        """
        self._f_presence   = _OneEuroFilter(self._freq, self._mincutoff, self._beta)
        self._f_gaze       = _OneEuroFilter(self._freq, self._mincutoff, self._beta)
        self._f_expression = _OneEuroFilter(self._freq, self._mincutoff, self._beta)
        logger.info("[Smoother] Filtres reinitialises (nouveau sujet / nouvelle session).")
