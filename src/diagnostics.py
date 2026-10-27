"""Diagnostic exports shared by training, final evaluation and reviewed analysis."""
from __future__ import annotations

import numpy as np
import pandas as pd

from src.eval import evaluate_binary


def select_errors(predictions, limit=5, exclude_ids=()):
    """Alternate real FP/FN by confidence, keeping deterministic distinct IDs."""
    errors = predictions.loc[(predictions.label != predictions.prediction)
                             & ~predictions.id.isin(exclude_ids)].copy()
    errors['error_type'] = np.where(errors.label == 0, 'false_positive', 'false_negative')
    errors['confidence'] = np.maximum(errors.probability_malicious, 1-errors.probability_malicious)
    errors = errors.sort_values(['confidence', 'id'], ascending=[False, True])
    groups = {label: group.index.tolist() for label, group in errors.groupby('label')}
    selected = []
    while len(selected) < limit and any(groups.values()):
        for label in [0, 1]:
            if groups.get(label) and len(selected) < limit:
                selected.append(groups[label].pop(0))
    return errors.loc[selected].copy()


def flat_metrics(metrics):
    """Flatten the fixed [BENIGN, MALICIOUS] confusion matrix into CSV fields."""
    result = {key: value for key, value in metrics.items() if key != 'confusion_matrix'}
    result.update(zip(('tn', 'fp', 'fn', 'tp'), np.asarray(metrics['confusion_matrix']).ravel().tolist()))
    return result


def export_diagnostics(model, rows, metrics, probabilities, predictions, output, prefix):
    """Write raw predictions, source scores, review sheets and confusion matrix."""
    detail = rows[['id', 'source_dataset', 'label']].copy()
    detail['probability_malicious'] = probabilities
    detail['prediction'] = predictions
    detail.to_csv(output/f'{prefix}_predictions.csv', index=False)
    sources = [dict(source_dataset=source, **flat_metrics(evaluate_binary(
        group.label, group.prediction, group.probability_malicious)))
        for source, group in detail.groupby('source_dataset')]
    pd.DataFrame(sources).to_csv(output/f'{prefix}_per_source.csv', index=False)
    errors = select_errors(detail)
    errors['code_excerpt'] = errors.id.map(rows.set_index('id').code).str.slice(0, 1500)
    errors['review_reason'] = ''
    errors.to_csv(output/f'{prefix}_errors.csv', index=False)

    names = model.named_steps['tfidf'].get_feature_names_out()
    coefficients = model.named_steps['classifier'].coef_[0]
    indices = np.argsort(coefficients)
    top = [dict(label=label, rank=rank, feature=names[index],
                coefficient=float(coefficients[index]), category='', review_note='')
           for label, chosen in [('BENIGN', indices[:20]), ('MALICIOUS', indices[-20:][::-1])]
           for rank, index in enumerate(chosen, 1)]
    pd.DataFrame(top).to_csv(output/f'{prefix}_coefficients.csv', index=False)
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    from sklearn.metrics import ConfusionMatrixDisplay
    figure, axis = plt.subplots(figsize=(5, 4))
    ConfusionMatrixDisplay(np.array(metrics['confusion_matrix']),
                           display_labels=['BENIGN', 'MALICIOUS']).plot(ax=axis, colorbar=False)
    axis.set_title(f'{prefix}: {model.named_steps["tfidf"].analyzer}')
    figure.tight_layout()
    figure.savefig(output/f'{prefix}_confusion_matrix.png', dpi=160)
    plt.close(figure)
