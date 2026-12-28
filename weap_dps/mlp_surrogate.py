# -*- coding: utf-8 -*-
"""
mlp_surrogate.py — Wrapper del WEAP-HydroMLP para uso desde el bridge DPS.

Provee dos modos de inferencia:

  predict_horizon(X)
      Forward end-to-end sobre toda la trayectoria (1872 weeks).
      Útil para Opción A (política estática) y para sanity checks.

  rollout_with_policy(initial_X, policy_fn, n_years, ...)
      Loop año a año. Después del warmup, cada año la policy_fn decide
      las acciones para los próximos 52 weeks basándose en el estado
      observado/predicho hasta ese punto. Implementa Opción B (adaptive).

Internamente cachea el checkpoint en CPU y reutiliza el modelo entre llamadas.
"""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path
from typing import Callable

import numpy as np
import pandas as pd
import torch

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# Categorías del manifest que corresponden al output de gw_net (524 vars)
GW_TYPES = {"GW", "GW_flux", "AP_wells", "Ag_wells"}

from weap_dps.config_weap import (
    CKPT_PATH, SCALERS_PATH, TRANSFORM_PARAMS_PATH, MANIFEST_PATH,
    WARMUP_WEEKS, WEEKS_PER_YEAR, ZARR_TEMPLATE_PATH,
    DOTACION_SUBSISTENCIA_LPD, POZOS_OBSERVACION,
)
from rdm_mlp.models.lightning_module import WEAPHydroMLPLightning

logger = logging.getLogger(__name__)


def _NORM_PPF(p: float) -> float:
    """Cuantil de la normal estandar, sin arrastrar scipy al rollout.

    `_extract_state` se llama en cada decision de cada escenario de cada
    evaluacion; importar scipy.stats ahi costaba mas que la propia cuenta.
    """
    from statistics import NormalDist
    return NormalDist().inv_cdf(p)


class MLPSurrogate:
    """Wrapper que mantiene el modelo cargado y los helpers de I/O."""

    def __init__(self, ckpt_path: Path | None = None,
                 device: str = "cpu",
                 manifest_path: Path | None = None,
                 scalers_path: Path | None = None,
                 transform_params_path: Path | None = None):
        ckpt_path = ckpt_path or CKPT_PATH
        manifest_path = manifest_path or MANIFEST_PATH
        scalers_path = scalers_path or SCALERS_PATH
        transform_params_path = transform_params_path or TRANSFORM_PARAMS_PATH

        logger.info("Loading checkpoint: %s", ckpt_path)
        self.model = WEAPHydroMLPLightning.load_from_checkpoint(
            str(ckpt_path), map_location=device,
        )
        self.model.eval()
        self.device = torch.device(device)

        # Hparams nested
        self.hp = self.model.hparams
        self.n_x = self.hp["model"]["n_x"]
        self.n_gw = self.hp["model"]["n_gw"]
        self.n_surface = self.hp["model"]["n_surface"]
        self.gw_lag_map = self.hp["model"].get("gw_lag_map", {})

        # Scalers (para denormalizar predicciones)
        scal = np.load(scalers_path)
        self.x_mean = scal["X_mean"] if "X_mean" in scal.files else scal.get("x_mean")
        self.x_std  = scal["X_std"]  if "X_std"  in scal.files else scal.get("x_std")
        self.y_mean = scal["Y_mean"] if "Y_mean" in scal.files else scal.get("y_mean")
        self.y_std  = scal["Y_std"]  if "Y_std"  in scal.files else scal.get("y_std")

        # Transforms (log/arcsinh por variable) — son por variable en orden RAW.
        # Hay que filtrar con y_keep_indices para mapear al orden de Y_filtered.
        tp = np.load(transform_params_path, allow_pickle=True)
        self.transform_alpha = float(tp.get("alpha", 0.1))

        raw_methods_y = tp.get("transform_method_y")
        y_keep = tp.get("y_keep_indices")
        if raw_methods_y is not None and y_keep is not None:
            # Orden filtrado (n_targets_filtered = n_gw + n_surface)
            self.transform_methods_y_filt = np.array(
                [str(raw_methods_y[i]) for i in y_keep],
                dtype=object,
            )
        else:
            self.transform_methods_y_filt = None

        # X transform methods filtrados por x_keep_indices (orden = X_filtered)
        raw_methods_x = tp.get("transform_method_x")
        x_keep = tp.get("x_keep_indices")
        if raw_methods_x is not None and x_keep is not None:
            self.transform_methods_x_filt = np.array(
                [str(raw_methods_x[i]) for i in x_keep],
                dtype=object,
            )
        else:
            self.transform_methods_x_filt = None

        # Target names — split en GW (524) y Surface (142) según Type.
        # (subset_x_scalers() se llama después, desde PipeWEAP, cuando el
        #  template revela que el modelo consume menos columnas que X_filtered)
        # Además, separa el array de transform_methods en GW vs Surface
        # con el mismo orden que el modelo entrega gw_pred/surf_pred.
        (self.target_names_gw, self.target_names_surf,
         self.transform_methods_gw, self.transform_methods_surf) = \
            self._load_target_names_and_methods(manifest_path)

        logger.info("Loaded MLP: n_x=%d  n_gw=%d  n_surface=%d  device=%s",
                    self.n_x, self.n_gw, self.n_surface, device)
        logger.info("  target_names: GW=%d  Surface=%d",
                    len(self.target_names_gw), len(self.target_names_surf))

    def _load_target_names_and_methods(self, manifest_path: Path):
        """
        Carga nombres + scalers + transform_methods para GW y Surface,
        respetando el orden EXACTO del output del modelo.

        Mismo patrón que `evaluate_recursive.py` del repo del modelo:
          - gw_idx_filt   = posiciones (en Y_filtered 0..665) de las vars GW
          - surface_idx_filt = el resto
          - scalers y transforms se indexan por estas posiciones, NO con
            slicing [:n_gw] (que era el bug original).

        Returns
        -------
        (gw_names, surf_names, gw_methods, surf_methods)
        Además rellena self.gw_idx_filt, self.surface_idx_filt,
        self.y_mean_gw, self.y_std_gw, self.y_mean_surf, self.y_std_surf.
        """
        # Fuente preferida: los índices que dejó `extract_data.py` en el
        # template, calculados con la MISMA build_indices que usa el DataModule.
        # Re-derivarlos del orden de filas del manifest NO sirve: ese espacio
        # (filas role=target) no coincide con las columnas de Y_filtered
        # (685 vs 677) y produce IndexError al indexar los scalers.
        gw_idx_filt = surf_idx_filt = None
        gw_names = surf_names = None
        try:
            tpl = np.load(ZARR_TEMPLATE_PATH, allow_pickle=True)
            if "gw_idx_filt" in tpl and "surface_idx_filt" in tpl:
                gw_idx_filt = np.asarray(tpl["gw_idx_filt"], dtype=int)
                surf_idx_filt = np.asarray(tpl["surface_idx_filt"], dtype=int)
                if "target_names_filtered" in tpl:
                    tn = list(tpl["target_names_filtered"])
                    gw_names = [tn[i] for i in gw_idx_filt]
                    surf_names = [tn[i] for i in surf_idx_filt]
                logger.info("Índices GW/Surface tomados del template "
                            "(n_gw=%d, n_surface=%d)", len(gw_idx_filt), len(surf_idx_filt))
        except Exception as exc:      # noqa: BLE001
            logger.warning("No se pudieron leer los índices del template (%s)", exc)

        df = pd.read_csv(manifest_path)
        targets = df[df["role"] == "target"].reset_index(drop=True)
        if gw_idx_filt is None:       # fallback legacy (layout antiguo)
            gw_mask = targets["Type"].isin(GW_TYPES).to_numpy()
            gw_idx_filt   = np.where(gw_mask)[0]
            surf_idx_filt = np.where(~gw_mask)[0]
            gw_names   = targets.loc[gw_mask,  "column"].tolist()
            surf_names = targets.loc[~gw_mask, "column"].tolist()
        if gw_names is None:
            gw_names   = [f"gw_{i}"   for i in gw_idx_filt]
            surf_names = [f"surf_{i}" for i in surf_idx_filt]

        # Scalers indexados por filt_idx
        if self.y_mean is not None and self.y_std is not None:
            self.y_mean_gw   = np.asarray(self.y_mean)[gw_idx_filt]
            self.y_std_gw    = np.asarray(self.y_std)[gw_idx_filt]
            self.y_mean_surf = np.asarray(self.y_mean)[surf_idx_filt]
            self.y_std_surf  = np.asarray(self.y_std)[surf_idx_filt]
        else:
            self.y_mean_gw = self.y_std_gw = None
            self.y_mean_surf = self.y_std_surf = None

        # Transform methods indexados por filt_idx
        if self.transform_methods_y_filt is not None:
            gw_methods   = np.asarray(self.transform_methods_y_filt)[gw_idx_filt]
            surf_methods = np.asarray(self.transform_methods_y_filt)[surf_idx_filt]
        else:
            gw_methods   = np.array(["none"] * len(gw_names),   dtype=object)
            surf_methods = np.array(["none"] * len(surf_names), dtype=object)

        self.gw_idx_filt      = gw_idx_filt
        self.surface_idx_filt = surf_idx_filt

        for nm, names, n_exp in (("GW",      gw_names,   self.n_gw),
                                  ("Surface", surf_names, self.n_surface)):
            if len(names) != n_exp:
                logger.warning("Mismatch %s: manifest=%d, modelo=%d",
                                nm, len(names), n_exp)

        return gw_names, surf_names, gw_methods, surf_methods

    # ─────────────────────────────────────────────────────────────────
    # Desnormalización por columnas sueltas
    # ─────────────────────────────────────────────────────────────────
    def _inv_transform(self, vals: np.ndarray, method: str) -> np.ndarray:
        """Inversa de log / arcsinh / identidad (misma convención que denormalize_y)."""
        method = str(method)
        if method == "log":
            return np.maximum(np.exp(np.clip(vals, -30, 30)) - self.transform_alpha, 0.0)
        if method == "arcsinh":
            return np.sinh(vals) * self.transform_alpha
        return vals

    def denormalize_y_cols(self, y_norm: np.ndarray, cols, kind: str = "surface") -> np.ndarray:
        """Desnormaliza SOLO las columnas pedidas de gw/surface.

        `denormalize_y` exige el bloque completo. Para el estado de la política
        se necesitan 3 o 4 columnas por año, y desnormalizar 126 o 318 en cada
        decisión multiplica el costo del rollout sin ninguna ganancia.
        """
        mean = self.y_mean_gw if kind == "gw" else self.y_mean_surf
        std = self.y_std_gw if kind == "gw" else self.y_std_surf
        meth = self.transform_methods_gw if kind == "gw" else self.transform_methods_surf
        cols = np.asarray(cols, dtype=int)
        out = y_norm[..., cols] * std[cols] + mean[cols]
        if meth is None:
            return out
        for k, j in enumerate(cols):
            out[..., k] = self._inv_transform(out[..., k], meth[j])
        return out

    def denormalize_x_cols(self, x_norm: np.ndarray, cols) -> np.ndarray:
        """Inversa exacta de normalize_x_value, vectorizada por columnas."""
        cols = np.asarray(cols, dtype=int)
        out = x_norm[..., cols] * self.x_std[cols] + self.x_mean[cols]
        if self.transform_methods_x_filt is None:
            return out
        for k, j in enumerate(cols):
            out[..., k] = self._inv_transform(out[..., k], self.transform_methods_x_filt[j])
        return out

    # ─────────────────────────────────────────────────────────────────
    # Alineación de escaladores con el espacio de columnas del modelo
    # ─────────────────────────────────────────────────────────────────
    def subset_x_scalers(self, x_idx) -> None:
        """Recorta x_mean/x_std/transform_methods_x al espacio que consume el modelo.

        Los escaladores se guardan en el espacio de X_filtered (527 columnas),
        pero el modelo consume el sub-conjunto que activa el manifest (519). El
        template ya viene recortado, así que `normalize_x_value(v, 36)` mezclaba
        dos espacios: la columna 36 del template contra el escalador 36 de
        X_filtered. Las 8 columnas de acción caían en escaladores ajenos y la
        acción se inyectaba con z-scores de hasta -19 σ — fuera de todo lo que
        el modelo vio, y sin llegar nunca a su columna real.
        """
        idx = np.asarray(x_idx, dtype=int)
        if self.x_mean is None or len(self.x_mean) == len(idx):
            return                                    # ya alineados
        if idx.max() >= len(self.x_mean):
            raise ValueError(
                f"x_idx apunta a la columna {idx.max()} pero los escaladores "
                f"tienen {len(self.x_mean)}. Template y scalers no son del mismo modelo.")
        n_before = len(self.x_mean)
        self.x_mean = self.x_mean[idx]
        self.x_std = self.x_std[idx]
        if self.transform_methods_x_filt is not None:
            self.transform_methods_x_filt = self.transform_methods_x_filt[idx]
        logger.info("Escaladores de X alineados al modelo: %d → %d columnas",
                    n_before, len(self.x_mean))

    # ─────────────────────────────────────────────────────────────────
    # Normalización de inputs (para inyectar acciones/q en X_tensor)
    # ─────────────────────────────────────────────────────────────────
    def normalize_x_value(self, raw_value: float, col_idx: int) -> float:
        """
        Convierte un valor RAW a su forma normalizada para inyectar en X_tensor.

        Aplica:
          1. transform (log/arcsinh/none) usando transform_methods_x_filt[col_idx]
          2. z-score: (val - x_mean[col_idx]) / x_std[col_idx]

        Args
        ----
        raw_value : valor en unidades físicas (0/1 para act_*; Mm³/yr para q_*)
        col_idx   : índice de la columna en X_filtered (orden del modelo)

        Returns
        -------
        valor normalizado, listo para inyectar en X_tensor[..., col_idx]
        """
        if self.x_mean is None or self.x_std is None:
            return float(raw_value)

        # 1. Transform
        if self.transform_methods_x_filt is not None and col_idx < len(self.transform_methods_x_filt):
            method = str(self.transform_methods_x_filt[col_idx])
        else:
            method = "none"
        alpha = self.transform_alpha
        if method == "log":
            # log(y + alpha). Para act_X=0 → log(alpha) ≈ -2.3 (válido)
            transformed = float(np.log(max(raw_value + alpha, 1e-12)))
        elif method == "arcsinh":
            transformed = float(np.arcsinh(raw_value / alpha))
        else:
            transformed = float(raw_value)

        # 2. z-score
        mean = float(self.x_mean[col_idx])
        std  = float(self.x_std[col_idx]) if self.x_std[col_idx] > 1e-12 else 1.0
        return (transformed - mean) / std

    # ─────────────────────────────────────────────────────────────────
    # Inferencia
    # ─────────────────────────────────────────────────────────────────
    @torch.no_grad()
    def predict_horizon(self, X: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        """
        Forward end-to-end sobre toda la trayectoria.

        Args
        ----
        X : np.ndarray  (T, n_x)  — ya NORMALIZADO (igual que durante training)

        Returns
        -------
        gw_pred_norm      : (T, n_gw)
        surface_pred_norm : (T, n_surface)
        """
        assert X.ndim == 2 and X.shape[1] == self.n_x, \
            f"X shape mismatch: got {X.shape}, expected (T, {self.n_x})"
        x_t = torch.tensor(X[None, ...], dtype=torch.float32, device=self.device)
        gw, surf = self.model.model.forward_sequence(
            x_t, warmup_steps=WARMUP_WEEKS,
        )
        return gw[0].cpu().numpy(), surf[0].cpu().numpy()

    @torch.no_grad()
    def rollout_with_policy(
        self,
        X_template: np.ndarray,
        policy_fn: Callable[[dict, int], dict],
        n_years: int,
        action_col_idx: dict,
        spin_up_years: int = 0,
        periodo_decision: int = WEEKS_PER_YEAR,
    ) -> dict:
        """
        Rollout O(T) año a año con decisiones de política adaptive (Opción B).

        Implementación rápida: una sola pasada por todos los timesteps,
        emulando `forward_sequence` del modelo (lag-replacement GW desde
        el buffer de predicciones), pero ANTES de cada año-boundary aplica
        la decisión de política para los próximos 52 weeks.

        ~10-20 segundos por rollout (vs ~4 min de la versión que re-predecía
        toda la trayectoria por cada año).
        """
        T, F = X_template.shape
        device = self.device
        n_gw, n_surf = self.n_gw, self.n_surface

        # 1. Construir X y forzar acciones a 0 (NORMALIZADO) durante warmup + spin-up
        X = X_template.copy()
        pre_decision_end = WARMUP_WEEKS + spin_up_years * WEEKS_PER_YEAR
        # Precomputar el valor normalizado de 0 para cada columna de acción
        zero_norm = {nm: self.normalize_x_value(0.0, idx)
                     for nm, idx in action_col_idx.items()}
        for nm, idx in action_col_idx.items():
            X[:pre_decision_end, idx] = zero_norm[nm]

        X_tensor = torch.tensor(X[None, ...], dtype=torch.float32, device=device)

        # 2. Precomputar triples (X_col_idx, gw_var_idx, lag_offset) para el
        #    lag-replacement. Lo hago una vez fuera del loop temporal.
        lag_triples = self._get_lag_triples()

        # 3. Allocate output tensors
        gw_preds   = torch.zeros((1, T, n_gw),   device=device, dtype=torch.float32)
        surf_preds = torch.zeros((1, T, n_surf), device=device, dtype=torch.float32)

        # 4. Loop temporal único
        inner_model = self.model.model    # el WEAP_HydroMLP_Recursive
        actions_history = []
        policy_states = []
        year_idx = 0

        for t in range(T):
            # ── Decisión de política en cada año-boundary post spin-up ──
            # `periodo_decision` separa la CADENCIA de decision del anio. Por
            # omision es 52 y el rollout del DPS queda identico; el experimento
            # del decreto de escasez decide cada 26 semanas, que es la vigencia
            # del instrumento. `n_years` pasa a contar decisiones, no anios.
            if (t >= pre_decision_end
                and (t - pre_decision_end) % periodo_decision == 0
                and year_idx < n_years):
                state = self._extract_state(
                    gw_preds[0].cpu().numpy(),
                    surf_preds[0].cpu().numpy(),
                    t_end_observed=t,
                    # X (numpy, pre-tensor) sirve para la demanda: el rollout
                    # solo sobreescribe columnas de accion, y la demanda ya
                    # viene aplicada por scenario_builder.
                    x_norm=X,
                )
                actions = policy_fn(state, year_idx)
                policy_states.append(state)
                actions_history.append(actions)
                year_idx += 1
                # Pisar las próximas 52 semanas (o lo que reste hasta T)
                # IMPORTANTE: normalizar el valor raw antes de inyectar en X_tensor
                t_end = min(t + periodo_decision, T)
                for nm, idx in action_col_idx.items():
                    if nm in actions:
                        norm_val = self.normalize_x_value(float(actions[nm]), idx)
                        X_tensor[0, t:t_end, idx] = norm_val

            # ── Construir x_t (clon para no mutar X_tensor original) ──
            x_t = X_tensor[:, t, :].clone()

            # ── Lag-replacement vectorizado (solo después del warmup) ──
            if t >= WARMUP_WEEKS and self._lag_cols_t is not None:
                # t_lag por triple
                t_lag = t - self._lag_offs_t                  # (n_triples,)
                mask = (t_lag >= WARMUP_WEEKS) & (self._lag_vars_t < n_gw)
                if mask.any():
                    valid_cols   = self._lag_cols_t[mask]
                    valid_vars   = self._lag_vars_t[mask]
                    valid_t_lags = t_lag[mask]
                    # gw_preds shape (1, T, n_gw) — indexar (0, valid_t_lags, valid_vars)
                    replacements = gw_preds[0, valid_t_lags, valid_vars]
                    x_t[0, valid_cols] = replacements

            # ── Forward step ──
            gw_t, surf_t = inner_model(x_t)
            gw_preds[:,   t, :] = gw_t
            surf_preds[:, t, :] = surf_t

        # 5. Return como numpy
        return {
            "gw":      gw_preds[0].cpu().numpy(),
            "surface": surf_preds[0].cpu().numpy(),
            "X_used":  X_tensor[0].cpu().numpy(),
            "actions_history": np.array(
                [[a.get(k, 0.0) for k in action_col_idx] for a in actions_history],
                dtype=np.float32,
            ),
            "policy_states": policy_states,
        }

    @torch.no_grad()
    def rollout_with_policy_batch(
        self,
        X_templates: list,
        policy_fns: list,
        n_years: int,
        action_col_idx: dict,
        spin_up_years: int = 0,
        periodo_decision: int = WEEKS_PER_YEAR,
    ) -> list:
        """Los B escenarios a la vez, en un solo batch por paso de tiempo.

        POR QUE EXISTE. `rollout_with_policy` llama al MLP con `x_t` de forma
        (1, F): un batch de tamanio uno, 2392 veces por evaluacion. Con
        matrices tan chicas el costo lo domina el despacho de PyTorch y no la
        aritmetica, de modo que el 78% del tiempo de una evaluacion se va en
        `forward` y el 56% en `torch._C._nn.linear` solo. Los 12 mundos se
        recorrian ademas en un `for` secuencial.

        QUE SE PUEDE Y QUE NO. El rollout es recursivo EN EL TIEMPO —los lags
        de agua subterranea se reemplazan con predicciones propias—, asi que
        los pasos no se pueden paralelizar. Pero los MUNDOS son independientes
        entre si: comparten el modelo y diferen solo en su X. Corriendolos
        juntos el numero de llamadas a `linear` baja por B con el mismo trabajo
        aritmetico.

        DEVUELVE exactamente la misma lista de dicts que daria llamar
        `rollout_with_policy` una vez por escenario, en el mismo orden. La
        equivalencia numerica esta verificada contra el camino original.

        UNA POLITICA POR MUNDO, Y NO ES UN DETALLE. `policy_fns` es una LISTA
        de B funciones, no una sola. La politica de crecimiento lleva estado
        DENTRO de un rollout —la capacidad ya instalada y la decision en que se
        comprometio la ultima campania— y lo reinicia cuando ve `year_idx == 0`.
        Recorriendo los mundos de a uno eso funciona, porque cada rollout
        empieza por su propio year_idx 0; intercalados, un solo objeto de
        politica repartiria la misma capacidad entre los doce mundos. Construir
        B politicas con los MISMOS parametros cuesta nada y es lo unico que
        mantiene la equivalencia con el camino original.
        """
        B = len(X_templates)
        if B == 0:
            return []
        if callable(policy_fns):
            raise TypeError(
                "rollout_with_policy_batch necesita UNA POLITICA POR MUNDO: "
                "pasar una sola funcion comparte su estado interno entre los "
                "escenarios y las acciones salen mezcladas. Construir "
                "[_build_policy_from_params(P) for _ in range(B)].")
        if len(policy_fns) != B:
            raise ValueError(
                f"{len(policy_fns)} politicas para {B} escenarios: hace falta "
                "exactamente una por mundo.")
        T, F = X_templates[0].shape
        for k, Xt in enumerate(X_templates):
            if Xt.shape != (T, F):
                raise ValueError(
                    f"el escenario {k} tiene forma {Xt.shape} y el primero "
                    f"{(T, F)}: el batch exige un horizonte comun. Correr por "
                    "el camino de a uno.")
        device = self.device
        n_gw, n_surf = self.n_gw, self.n_surface

        pre_decision_end = WARMUP_WEEKS + spin_up_years * WEEKS_PER_YEAR
        zero_norm = {nm: self.normalize_x_value(0.0, idx)
                     for nm, idx in action_col_idx.items()}
        Xs = []
        for Xt in X_templates:
            X = Xt.copy()
            for nm, idx in action_col_idx.items():
                X[:pre_decision_end, idx] = zero_norm[nm]
            Xs.append(X)
        X_np = np.stack(Xs, 0)                               # (B, T, F)
        X_tensor = torch.tensor(X_np, dtype=torch.float32, device=device)

        self._get_lag_triples()
        gw_preds = torch.zeros((B, T, n_gw), device=device, dtype=torch.float32)
        surf_preds = torch.zeros((B, T, n_surf), device=device,
                                 dtype=torch.float32)

        inner_model = self.model.model
        hist = [[] for _ in range(B)]
        estados = [[] for _ in range(B)]
        year_idx = 0

        for t in range(T):
            if (t >= pre_decision_end
                    and (t - pre_decision_end) % periodo_decision == 0
                    and year_idx < n_years):
                # Una sola copia a numpy para todo el batch. Hacerla dentro del
                # bucle de mundos costaria B copias de (T, n_gw) por decision,
                # que es justamente lo que se vino a evitar.
                gw_np = gw_preds.cpu().numpy()
                surf_np = surf_preds.cpu().numpy()
                t_end = min(t + periodo_decision, T)
                for b in range(B):
                    state = self._extract_state(
                        gw_np[b], surf_np[b], t_end_observed=t, x_norm=X_np[b])
                    actions = policy_fns[b](state, year_idx)
                    estados[b].append(state)
                    hist[b].append(actions)
                    for nm, idx in action_col_idx.items():
                        if nm in actions:
                            X_tensor[b, t:t_end, idx] = self.normalize_x_value(
                                float(actions[nm]), idx)
                year_idx += 1

            x_t = X_tensor[:, t, :].clone()                  # (B, F)

            if t >= WARMUP_WEEKS and self._lag_cols_t is not None:
                t_lag = t - self._lag_offs_t
                mask = (t_lag >= WARMUP_WEEKS) & (self._lag_vars_t < n_gw)
                if mask.any():
                    # (B, n_validos): la misma seleccion de columnas para todos
                    # los mundos, cada uno con SUS propias predicciones.
                    x_t[:, self._lag_cols_t[mask]] = gw_preds[
                        :, t_lag[mask], self._lag_vars_t[mask]]

            gw_t, surf_t = inner_model(x_t)
            gw_preds[:, t, :] = gw_t
            surf_preds[:, t, :] = surf_t

        gw_out = gw_preds.cpu().numpy()
        surf_out = surf_preds.cpu().numpy()
        X_out = X_tensor.cpu().numpy()
        return [{
            "gw": gw_out[b],
            "surface": surf_out[b],
            "X_used": X_out[b],
            "actions_history": np.array(
                [[a.get(k, 0.0) for k in action_col_idx] for a in hist[b]],
                dtype=np.float32),
            "policy_states": estados[b],
        } for b in range(B)]

    def _get_lag_triples(self) -> list[tuple[int, int, int]]:
        """
        Convierte gw_lag_map ({'gw{var}_lag{offset}': col_idx}) en una lista
        de (col_idx, var_idx, lag_offset) iterable de una vez. Cacheado.
        """
        if hasattr(self, "_lag_triples_cache"):
            return self._lag_triples_cache
        triples = []
        for key, col_idx in self.gw_lag_map.items():
            if "_lag" not in key:
                continue
            try:
                var_part, lag_part = key.split("_lag")
                var_idx = int(var_part.replace("gw", ""))
                lag_off = int(lag_part)
                triples.append((int(col_idx), var_idx, lag_off))
            except ValueError:
                continue
        self._lag_triples_cache = triples
        # Tensores para indexado vectorizado
        if triples:
            cols = torch.tensor([t[0] for t in triples], dtype=torch.long, device=self.device)
            vars_ = torch.tensor([t[1] for t in triples], dtype=torch.long, device=self.device)
            lags = torch.tensor([t[2] for t in triples], dtype=torch.long, device=self.device)
            self._lag_cols_t = cols
            self._lag_vars_t = vars_
            self._lag_offs_t = lags
        else:
            self._lag_cols_t = self._lag_vars_t = self._lag_offs_t = None
        logger.info("Lag triples cacheadas: %d entradas", len(triples))
        return triples

    # ─────────────────────────────────────────────────────────────────
    # State extraction
    # ─────────────────────────────────────────────────────────────────
    def configure_policy_state(self, feature_names: list[str]) -> None:
        """Precalcula los índices que necesita el estado ampliado de la política.

        Se llama una vez desde PipeWEAP. Sin esto, `_extract_state` solo entrega
        los agregados de GW (el estado histórico, ciego a J2/J3/J4/J6).
        """
        import re as _re
        ts, tg = self.target_names_surf, self.target_names_gw

        # pueblos con AMBAS series: el deficit relativo necesita demanda, que es
        # un INPUT. El manifest activo deja 5 unmet y 4 demanda -> se usan los 4
        # que tienen las dos. Los demas no pueden entrar en un ratio.
        unmet = {n.split("__", 1)[1]: i for i, n in enumerate(ts)
                 if n.startswith("AP_UnmetDemand__")}
        dem = {n.split("__", 1)[1]: i for i, n in enumerate(feature_names)
               if n.startswith("AP_WaterDemand__")}
        towns = sorted(set(unmet) & set(dem))
        self._st_towns = towns
        self._st_unmet_y = [unmet[t] for t in towns]
        self._st_dem_x = [dem[t] for t in towns]
        # Población por pueblo: define la demanda de subsistencia contra la que
        # se mide el déficit (ver DOTACION_SUBSISTENCIA_LPD). Si falta la columna
        # de algún pueblo, ese pueblo cae al criterio antiguo (demanda total).
        pop = {n[len("AP_Poblacion__"):-len("_(cap)")]: i
               for i, n in enumerate(feature_names)
               if n.startswith("AP_Poblacion__") and n.endswith("_(cap)")}
        self._st_pop_x = [pop.get(t, -1) for t in towns]
        if -1 in self._st_pop_x:
            logger.warning("Sin poblacion para %s: su deficit se medira contra "
                           "la demanda total, no contra la subsistencia",
                           [t for t, i in zip(towns, self._st_pop_x) if i < 0])

        self._st_agr_unmet = [i for i, n in enumerate(ts)
                              if n.startswith("AGR_UnmetDemand__")]
        # El déficit agrícola se normaliza contra el AGUA DE RIEGO entregada,
        # no contra la producción: la producción está en kg/año y el déficit en
        # m³/s, y esa razón no significa nada (daba 0.99 constante).
        self._st_agr_irr = [i for i, n in enumerate(ts)
                            if n.startswith("AGR_DailyIrrigation_m3")]
        self._st_zcoast = [i for i, n in enumerate(tg)
                           if n.startswith("WF_Zvalue__")
                           and _re.search(r"(APU_Q09|APR_Q09|Pozo_Costero)", n)]

        # links por tipo, para la fraccion de camiones
        self._st_truck, self._st_supply = [], []
        for i, n in enumerate(ts):
            if n.startswith("AP_TransmissionLinks__") and "_to_" in n:
                self._st_supply.append(i)
        self._st_gw_storage = [i for i, n in enumerate(tg)
                               if n.startswith("SHAC_storage_")]

        # ── Estado observable: pozos de monitoreo e índices de precipitación ──
        idx_gw = {n: i for i, n in enumerate(tg)}
        # Pareado (clave, columna) y NO una lista posicional: con una lista, un
        # pozo ausente del modelo corre la numeracion y `sgi_3` pasaria a ser el
        # pozo 2 sin que nada avise.
        self._st_pozos_kv = [(f"sgi_{i + 1}", idx_gw[p])
                             for i, p in enumerate(POZOS_OBSERVACION)
                             if p in idx_gw]
        self._st_pozos = [j for _, j in self._st_pozos_kv]
        if not self._st_pozos:
            raise SystemExit(
                "Ningun pozo de POZOS_OBSERVACION existe en el modelo. El estado "
                "de la politica quedaria ciego al acuifero: revisa los nombres "
                "contra surrogate.target_names_gw.")
        if len(self._st_pozos) != len(POZOS_OBSERVACION):
            faltan = [p for p in POZOS_OBSERVACION if p not in idx_gw]
            logger.warning("Pozos de observacion no encontrados en el modelo: %s. "
                           "El estado usara los %d disponibles.",
                           [p.split('__')[-1] for p in faltan], len(self._st_pozos))
        # SPI formal: gamma ajustada al registro historico 1989-2019 (ver
        # build_spi_reference.py). NO se usan las columnas PP_acum de X por dos
        # razones: estan construidas solo desde Subcuenca_Q01 —el SPI es un
        # indice de CUENCA— y vienen en z-score contra el ensamble, que es una
        # climatologia sintetica en vez del registro observado.
        import json as _json
        idx_x = {n: i for i, n in enumerate(feature_names)}
        self._st_precip = [idx_x[n] for n in feature_names
                           if n.startswith("Precipitation__Subcuenca_")
                           and n in idx_x]
        ref = Path(__file__).resolve().parent.parent / "data_weap" / "reference" / "spi_gamma.json"
        self._spi_ref = None
        if ref.exists() and self._st_precip:
            self._spi_ref = _json.loads(ref.read_text(encoding="utf-8"))["ventanas"]
        else:
            logger.warning("Sin %s o sin columnas de precipitacion: el SPI "
                           "quedara en 0 y la politica sera ciega al clima.",
                           ref.name)
        # ── Referencia del SGI ───────────────────────────────────────────────
        # El SGI se estandariza contra el registro OBSERVADO 1989-2020, igual
        # que el SPI (ver build_sgi_reference.py). Antes se usaba el z-score
        # contra la distribucion de ENTRENAMIENTO —949 corridas con las sequias
        # impuestas dentro—, de modo que un SGI y un SPI del mismo valor no eran
        # percentiles de la misma cosa y la politica los comparaba como si lo
        # fueran. DPS_SGI_REF=0 vuelve al comportamiento anterior para reproducir
        # corridas viejas.
        self._sgi_hist = os.environ.get("DPS_SGI_REF", "1") == "1"
        refg = (Path(__file__).resolve().parent.parent / "data_weap"
                / "reference" / "sgi_quantiles.json")
        self._sgi_ref = {}
        if self._sgi_hist and refg.exists():
            self._sgi_ref = _json.loads(refg.read_text(encoding="utf-8"))["pozos"]
        elif self._sgi_hist:
            logger.warning("Sin %s: el SGI cae al z-score de entrenamiento y NO "
                           "es comparable con el SPI. Corre "
                           "build_sgi_reference.py.", refg.name)
            self._sgi_hist = False
        # Pozos sin registro observado suficiente: quedan FUERA. Dejarlos con la
        # referencia vieja reintroduciria la mezcla de escalas que esto arregla.
        self._sgi_sin_ref = [k for k, _ in self._st_pozos_kv
                             if self._sgi_hist and k not in self._sgi_ref]
        # ── SGI con VENTANA PROPIA, expuesto como `sgi_w_prom` ──────────────
        # DPS_SGI_W_REF apunta a una referencia construida con otra ventana
        # (`build_sgi_reference.py --ventana N`). Es ADITIVO y va en una clave
        # DISTINTA de `sgi_prom`: ese lo leen como entrada las politicas ya
        # entrenadas, y cambiarle la ventana les movería el dominio del estado
        # sin reentrenarlas. Para que sirva hay que apuntar a un archivo entero
        # y no solo cambiar N, porque los nodos de la CDF empirica son los de
        # la media movil de ESA ventana.
        #
        # PARA QUE EXISTE. El SGI es el acuifero en unidades de SPI: un puntaje
        # normal contra el registro observado. A diferencia de `bsat` —un
        # cociente fisico en metros, cuyo umbral de 0.9365 no significa nada en
        # otra cuenca— un umbral de SGI < -1.04 es el percentil 15 en cualquier
        # parte. Es el candidato para una politica replicable.
        self._sgi_w_kv = []
        self._sgi_w_ventana = 0
        rsgw = os.environ.get("DPS_SGI_W_REF", "")
        if rsgw:
            pw = Path(rsgw)
            if not pw.exists():
                raise SystemExit(
                    f"DPS_SGI_W_REF apunta a {pw}, que no existe. Generalo con "
                    "`python weap_dps/build_sgi_reference.py --ventana N "
                    "--out <ese archivo>`.")
            _rw = _json.loads(pw.read_text(encoding="utf-8"))
            self._sgi_w_ventana = int(_rw.get("lookback", 0))
            for k_, j_ in self._st_pozos_kv:
                par = _rw["pozos"].get(k_)
                if par is not None:
                    self._sgi_w_kv.append((k_, j_, par))
            if not self._sgi_w_kv:
                raise SystemExit(
                    f"{pw.name} no trae ninguno de los pozos del modelo "
                    f"({[k for k, _ in self._st_pozos_kv]}): `sgi_w_prom` "
                    "quedaria constante y el gatillo no observaria nada.")
            logger.info("SGI con ventana propia: %d semanas, %d pozos (%s)",
                        self._sgi_w_ventana, len(self._sgi_w_kv),
                        ", ".join(k for k, _, _ in self._sgi_w_kv))
        if self._sgi_sin_ref:
            logger.warning(
                "SGI sin registro observado y por tanto INACTIVOS (quedan en 0): "
                "%s. No los pongas en el estado de la politica: serian una "
                "entrada muerta.", ", ".join(self._sgi_sin_ref))
        # ── Cociente de espesor saturado (analogo del Resuelvo 5) ───────────
        # El SGI de arriba es una transformacion de PROBABILIDAD contra el
        # registro observado, y la profundidad simulada queda fuera de ese
        # registro desde el primer punto de decision: una CDF empirica no
        # extrapola, de modo que el indice se pega en el piso (-4.75) siempre y
        # en todos los escenarios. Un umbral sobre el se dispara en k=0 en todos
        # los mundos y la dispersion del anio de construccion —la medida de
        # adaptacion— sale identicamente cero.
        #
        # `bsat_i` es el cociente razon = media_movil(TOP - prof - BOTM, W) /
        # promedio historico. Es adimensional (requisito de un instrumento
        # NACIONAL) y EXTRAPOLA, de modo que sigue discriminando fuera del
        # registro. Es ADITIVO: no toca `sgi_*`, asi que el DPS existente corre
        # igual. DPS_BSAT=0 lo apaga.
        self._bsat_kv = []
        self._bsat_ventana = 104
        # DPS_BSAT_REF permite usar una referencia con OTRA ventana. No basta
        # con cambiar W: el `denom` de cada pozo es el promedio historico de la
        # misma media movil, asi que una W distinta con el denom viejo deja el
        # cociente descentrado. Por eso se cambia el ARCHIVO entero, que
        # `build_bsat_reference.py --ventana W` genera consistente.
        # `bsat_ratio_w208.json` existe para comparar de igual a igual contra
        # spi_48 (208 semanas); sin la variable manda el de 104, que es el que
        # usaron todas las corridas anteriores.
        refb = Path(os.environ.get("DPS_BSAT_REF", "") or
                    (Path(__file__).resolve().parent.parent / "data_weap"
                     / "reference" / "bsat_ratio.json"))
        if os.environ.get("DPS_BSAT", "1") == "1" and refb.exists():
            _b = _json.loads(refb.read_text(encoding="utf-8"))
            self._bsat_ventana = int(_b.get("ventana", 104))
            for k_, p_ in _b["pozos"].items():
                if p_["feature"] in idx_gw:
                    self._bsat_kv.append((k_, idx_gw[p_["feature"]], p_))
                else:
                    logger.warning("bsat: %s no esta entre las salidas del "
                                   "emulador; queda fuera.", p_["pozo"])
        logger.info("Estado observable: %d/%d pozos de monitoreo (%d con "
                    "referencia historica), %d subcuencas de precipitacion, "
                    "SPI gamma %s, SGI %s",
                    len(self._st_pozos), len(POZOS_OBSERVACION),
                    len(self._sgi_ref), len(self._st_precip),
                    "1989-2019" if self._spi_ref else "AUSENTE",
                    "registro 1989-2020" if self._sgi_hist else "z-score de ENTRENAMIENTO")
        logger.info("Estado de politica: %d pueblos con unmet+demanda (%s), "
                    "%d pozos costeros, %d links de suministro",
                    len(towns), ", ".join(towns), len(self._st_zcoast),
                    len(self._st_supply))

    def set_truck_columns(self, truck_idx: list[int]) -> None:
        """Índices (en target_names_surf) de los links de camiones."""
        self._st_truck = list(truck_idx)

    def _extract_state(self, gw_norm: np.ndarray, surf_norm: np.ndarray,
                       t_end_observed: int, lookback: int = 52,
                       x_norm: np.ndarray | None = None) -> dict:
        """
        Resumen del estado del sistema en t=t_end_observed (decisión anual),
        promediando las últimas `lookback` semanas.

        Los agregados de GW van en espacio NORMALIZADO (son índices adimensionales
        que la política aprende a leer). Los términos ligados a objetivos
        (déficit, camiones, salinidad) se desnormalizan, porque son razones
        físicas y su escala tiene que ser comparable entre escenarios.
        """
        t0 = max(0, t_end_observed - lookback)
        gw_recent = gw_norm[t0:t_end_observed]
        # "gw_storage" debe ser almacenamiento, no el promedio de las 318
        # variables GW (que mezcla niveles, drenes y flujos inter-SHAC).
        gw_sto = (gw_recent[:, self._st_gw_storage]
                  if getattr(self, "_st_gw_storage", None) else gw_recent)
        st = {
            "gw_storage_avg": float(np.nanmean(gw_sto)),
            "gw_storage_min": float(np.nanmin(gw_sto)),
            "surface_avg":    float(np.nanmean(surf_norm[t0:t_end_observed])),
            "gw_trend":       float(np.nanmean(gw_sto[-13:]) - np.nanmean(gw_sto[:13]))
                              if gw_sto.shape[0] >= 26 else 0.0,
            "year_idx":       t_end_observed // WEEKS_PER_YEAR,
            # defaults: si configure_policy_state no corrio, el estado ampliado
            # queda neutro en vez de romper el rollout
            "ap_unmet_frac": 0.0, "truck_frac": 0.0,
            "agr_unmet_idx": 0.0, "z_coastal": 0.0,
            **{f"sgi_{i}": 0.0 for i in range(1, len(POZOS_OBSERVACION) + 1)},
            "sgi_prom": 0.0, "sgi_w_prom": 0.0,
            # OJO con el neutro del cociente: es 1.0, no 0.0. 1.0 es "el acuifero
            # esta en su promedio historico"; 0.0 seria "completamente desaguado"
            # y haria DISPARAR cualquier gatillo estructural. Importa porque
            # `dps_restringido.py --estado` lee con state.get(f, 0.0): un nombre
            # mal escrito ahi no falla, entrega 0.0 y la politica construye la
            # obra el primer anio creyendo el acuifero seco.
            **{f"bsat_{i}": 1.0 for i in range(1, 4)},
            "bsat_prom": 1.0,
            "spi_12": 0.0, "spi_24": 0.0,
        }

        # ── Variables observables ────────────────────────────────────────────
        # SGI: indice de nivel subterraneo estandarizado, analogo al SPI. El
        # nivel de cada pozo ya viene en z-score contra la distribucion del
        # entrenamiento, de modo que es ADIMENSIONAL y comparable entre pozos y
        # con los indices de precipitacion. En unidades fisicas no lo seria: un
        # pozo de 7 m y uno de 15 m no admiten comparacion directa, y el mas
        # profundo dominaria la entrada de la politica por pura escala.
        # SIGNO: la variable del modelo es PROFUNDIDAD al agua, donde mayor es
        # peor. El SGI se define sobre el NIVEL (cota = terreno - profundidad),
        # donde mayor es mejor. Como la cota de terreno es constante por pozo,
        # estandarizar la cota equivale a invertir el z-score de la profundidad.
        # Con referencia historica (por omision) el SGI es una transformacion de
        # PROBABILIDAD contra el registro observado, igual que el SPI: percentil
        # empirico de la profundidad media de la ventana, llevado al cuantil
        # normal. El signo negativo convierte profundidad en nivel, porque
        # Phi^-1(1-p) = -Phi^-1(p).
        _vals = []
        for k_, j_ in getattr(self, "_st_pozos_kv", []):
            par = self._sgi_ref.get(k_) if getattr(self, "_sgi_hist", False) else None
            if par is None:
                if getattr(self, "_sgi_hist", False):
                    continue             # sin registro observado: se deja en 0
                st[k_] = -float(np.nanmean(gw_recent[:, j_]))
                _vals.append(st[k_])
                continue
            # `denormalize_y_cols` indexa internamente: se le pasa el bloque
            # completo y la columna, no el bloque ya recortado.
            prof = float(np.nanmean(self.denormalize_y_cols(
                gw_recent, [j_], "gw")))
            p = float(np.interp(prof, par["prof"], par["prob"]))
            st[k_] = -float(_NORM_PPF(min(max(p, 1e-6), 1 - 1e-6)))
            _vals.append(st[k_])
        # Promedio de los pozos CON referencia, para las variantes de politica
        # legibles de dos entradas. Se expone aqui y no se calcula fuera porque
        # `_extract_state` es lo unico que sabe cuales quedaron activos.
        st["sgi_prom"] = float(np.mean(_vals)) if _vals else 0.0
        # Cociente de espesor saturado. Ventana PROPIA (104 semanas por omision,
        # los 2 anios que pide la decision estructural) y no el `lookback` de 52
        # del resto del estado: una inversion irreversible no debe reaccionar al
        # ciclo interanual. Se desnormaliza porque TOP, BOTM y el denominador
        # estan en metros y el cociente solo tiene sentido en unidades fisicas.
        _bv = []
        for k_, j_, par in getattr(self, "_bsat_kv", []):
            w_ = int(par.get("semanas", self._bsat_ventana))
            rec = gw_norm[max(0, t_end_observed - w_):t_end_observed]
            if rec.shape[0] == 0:
                continue
            prof = float(np.nanmean(self.denormalize_y_cols(rec, [j_], "gw")))
            st[k_] = (par["top"] - prof - par["botm"]) / par["denom"]
            _bv.append(st[k_])
        st["bsat_prom"] = float(np.mean(_bv)) if _bv else 1.0
        # SGI con ventana propia. Mismo puntaje normal que `sgi_prom` —percentil
        # empirico de la profundidad media de la ventana, llevado al cuantil
        # normal, con el signo invertido para pasar de profundidad a nivel— pero
        # sobre la ventana de DPS_SGI_W_REF en vez del `lookback` del estado.
        # Neutro 0.0: es un indice estandarizado, no un cociente.
        _sw = []
        for k_, j_, par in getattr(self, "_sgi_w_kv", []):
            w_ = int(par.get("semanas", self._sgi_w_ventana))
            rec = gw_norm[max(0, t_end_observed - w_):t_end_observed]
            if rec.shape[0] == 0:
                continue
            prof = float(np.nanmean(self.denormalize_y_cols(rec, [j_], "gw")))
            p = float(np.interp(prof, par["prof"], par["prob"]))
            _sw.append(-float(_NORM_PPF(min(max(p, 1e-6), 1 - 1e-6))))
        st["sgi_w_prom"] = float(np.mean(_sw)) if _sw else 0.0
        # SPI al FINAL de la ventana, no promediado: es un indice acumulado que
        # ya integra las 52 o 104 semanas previas, de modo que promediarlo
        # equivaldria a acumular dos veces.
        # SPI: la ACUMULACION sale de la precipitacion del propio run —la
        # politica observa el clima de SU futuro—, pero se estandariza contra la
        # gamma del REGISTRO HISTORICO. Estandarizar contra el propio futuro
        # dejaria el indice centrado en cero dentro de cada escenario y un mundo
        # permanentemente seco marcaria SPI ~ 0.
        ref = getattr(self, "_spi_ref", None)
        if ref and x_norm is not None and getattr(self, "_st_precip", None):
            from scipy import stats as _stats
            w_max = max(v["semanas"] for v in ref.values())
            ini = max(0, t_end_observed - w_max)
            pp = self.denormalize_x_cols(x_norm[ini:t_end_observed], self._st_precip)
            pp = np.maximum(np.nan_to_num(pp), 0.0).mean(axis=1)   # media de cuenca
            for nom, par in ref.items():
                w_ = int(par["semanas"])
                if len(pp) < w_:
                    continue
                acc = float(pp[-w_:].sum())
                q0 = float(par.get("prob_cero", 0.0))
                cdf = q0 + (1 - q0) * _stats.gamma.cdf(
                    acc, par["forma"], loc=0.0, scale=par["escala"])
                st[nom] = float(_stats.norm.ppf(np.clip(cdf, 1e-6, 1 - 1e-6)))
        if not hasattr(self, "_st_towns") or t_end_observed <= t0:
            return st

        sl = surf_norm[t0:t_end_observed]

        # J2: deficit AP relativo (m3/s en ambos -> la razon es adimensional).
        #
        # NO se acota a una dotacion de subsistencia por habitante. Se intento
        # definir D_sub = min(D, 200 L/hab/dia x poblacion) para no contar como
        # falla el recorte del consumo estival, pero la premisa era falsa: en el
        # modelo la poblacion es PLANA a lo largo del anio (razon intraanual
        # maximo/minimo = 1.020) mientras la demanda se TRIPLICA (3.001). Es
        # decir, WEAP representa la poblacion flotante de verano como un
        # multiplicador de demanda sobre poblacion residente constante, no como
        # mayor consumo por persona. El consumo por habitante real se mantiene en
        # 143 L/dia todo el anio, bajo los 200, de modo que un corte per capita
        # calculado sobre la poblacion residente clasificaba como discrecional el
        # agua de subsistencia de los visitantes.
        #
        # Separar residente de flotante exigiria informacion que el modelo no
        # entrega. Queda como limitacion declarada (§4.2 de la metodologia).
        if self._st_towns and x_norm is not None:
            u = self.denormalize_y_cols(sl, self._st_unmet_y, "surface")
            d = self.denormalize_x_cols(x_norm[t0:t_end_observed], self._st_dem_x)
            u = np.maximum(np.nan_to_num(u), 0.0).sum()
            d = np.maximum(np.nan_to_num(d), 0.0).sum()
            st["ap_unmet_frac"] = float(u / d) if d > 1e-9 else 0.0

        # J3: deficit agricola como INDICE normalizado (z-score), no como razon.
        # Se probaron dos denominadores y ninguno sirve:
        #   - produccion: esta en kg/año contra un deficit en m3/s
        #   - riego entregado (AGR_DailyIrrigation_m3): el MLP lo predice ~400
        #     contra 5.7e6 observados, esas columnas estan practicamente muertas
        # En WEAP observado la razon ya daba 0.944 y saturaba. El z-score no
        # mezcla unidades, es O(1) y varia con el estres agricola, que es lo
        # unico que la politica necesita leer.
        if self._st_agr_unmet:
            st["agr_unmet_idx"] = float(np.nanmean(sl[:, self._st_agr_unmet]))

        # J4: cuanto del suministro viene en camiones (la fuente cara)
        if getattr(self, "_st_truck", None) and self._st_supply:
            tk = np.maximum(np.nan_to_num(
                self.denormalize_y_cols(sl, self._st_truck, "surface")), 0).sum()
            tot = np.maximum(np.nan_to_num(
                self.denormalize_y_cols(sl, self._st_supply, "surface")), 0).sum()
            st["truck_frac"] = float(tk / tot) if tot > 1e-9 else 0.0

        # J6: interfaz salina en los pozos costeros. Se deja NORMALIZADA a
        # proposito: en metros son ~-25, y con pesos en [-3,3] la tanh de la
        # primera capa satura al instante y la entrada deja de informar. Las
        # demas entradas son razones en [0,1], asi que conviene que esta
        # tambien sea O(1).
        if self._st_zcoast:
            st["z_coastal"] = float(np.nanmean(
                gw_norm[t0:t_end_observed][:, self._st_zcoast]))
        return st

    # ─────────────────────────────────────────────────────────────────
    # Denormalización
    # ─────────────────────────────────────────────────────────────────
    def denormalize_y(self, y_norm: np.ndarray, kind: str = "gw") -> np.ndarray:
        """
        Aplica la inversa COMPLETA (z-score + transform) por columna.

        El modelo predice gw_pred (T, n_gw) y surf_pred (T, n_surface) en
        espacio normalizado. La normalización original fue:
            1. transform: log(y + alpha) o arcsinh(y / alpha) o identidad
            2. z-score: (y_t - mean) / std

        Para invertir:
            1. y_unstd = y_norm * std + mean
            2. y_raw = inverse_transform(y_unstd, method)
                       - log:     exp(y_unstd) - alpha
                       - arcsinh: sinh(y_unstd) * alpha
                       - none:    y_unstd

        kind ∈ {'gw', 'surface'}
        """
        if self.y_mean is None:
            return y_norm

        # IMPORTANTE: los scalers (y_mean/y_std) y los transform_methods estan en
        # orden de Y_filtered (manifest, mezcla GW+Surface). NO se pueden cortar
        # con [:n_gw] / [n_gw:]. Hay que indexar con gw_idx_filt / surface_idx_filt
        # (calculados en _load_target_names_and_methods).
        if kind == "gw":
            mean    = self.y_mean_gw
            std     = self.y_std_gw
            methods = self.transform_methods_gw
        elif kind == "surface":
            mean    = self.y_mean_surf
            std     = self.y_std_surf
            methods = self.transform_methods_surf
        else:
            raise ValueError(f"kind debe ser 'gw' | 'surface', recibí '{kind}'")

        if y_norm.shape[-1] != mean.shape[-1]:
            raise ValueError(
                f"y_norm tiene {y_norm.shape[-1]} columnas pero los scalers '{kind}' "
                f"tienen {mean.shape[-1]}. Revisa el slicing de Y_filtered."
            )

        # 1. z-score inverso
        y_unstd = y_norm * std + mean

        # 2. inversa de log / arcsinh por columna
        if methods is None or len(methods) != mean.shape[-1]:
            return y_unstd

        alpha = self.transform_alpha
        out = np.empty_like(y_unstd)
        for j, m in enumerate(methods):
            col = y_unstd[..., j]
            m = str(m)
            if m == "log":
                # clipear para evitar overflow en exp
                col_clip = np.clip(col, -30, 30)
                # No-negatividad: log se aplicó solo a variables positivas
                # (transmisión, suministro) → el valor físico no puede ser < 0.
                out[..., j] = np.maximum(np.exp(col_clip) - alpha, 0.0)
            elif m == "arcsinh":
                out[..., j] = np.sinh(col) * alpha
            else:
                out[..., j] = col
        return out
