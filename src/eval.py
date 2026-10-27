"""Shared binary metrics: BENIGN=0, MALICIOUS=1; rows=true, columns=predicted."""
from __future__ import annotations

import numpy as np
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support, roc_auc_score)


def evaluate_binary(y_true, y_pred, y_score=None) -> dict:
    """Return JSON-safe metrics; scores are for class 1 (probability or margin).

    AUROC is None if no scores are supplied or only one true class is present.
    Macro-F1 always averages the two fixed classes; undefined PR/F1 is zero.
    """
    truth, prediction = np.asarray(y_true), np.asarray(y_pred)
    if truth.ndim != 1 or prediction.shape != truth.shape or not len(truth):
        raise ValueError('Expected nonempty, aligned 1D labels')
    if not set(truth.tolist()) <= {0, 1} or not set(prediction.tolist()) <= {0, 1}:
        raise ValueError('Labels must be numeric 0/1')
    precision, recall, f1, support = precision_recall_fscore_support(
        truth, prediction, labels=[0, 1], zero_division=0)
    result = dict(n_samples=len(truth), accuracy=float(accuracy_score(truth, prediction)),
                  macro_f1=float(f1_score(truth, prediction, labels=[0, 1],
                                          average='macro', zero_division=0)),
                  auroc=None, confusion_matrix=confusion_matrix(
                      truth, prediction, labels=[0, 1]).tolist())
    for index, name in enumerate(('benign', 'malicious')):
        result.update({f'{name}_precision': float(precision[index]),
                       f'{name}_recall': float(recall[index]),
                       f'{name}_f1': float(f1[index]),
                       f'{name}_support': int(support[index])})
    if y_score is not None:
        score = np.asarray(y_score, dtype=float)
        if score.shape != truth.shape or not np.isfinite(score).all():
            raise ValueError('Expected one finite class-1 score per row')
        if len(np.unique(truth)) == 2:
            result['auroc'] = float(roc_auc_score(truth, score))
    return result
