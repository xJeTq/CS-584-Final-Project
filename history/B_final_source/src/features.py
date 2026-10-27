"""Trainable lexical baselines. Fit the entire Pipeline inside each CV fold."""
from __future__ import annotations

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline

from src.normalize import code_tokens, normalize_code, normalize_neutralized


def build_pipeline(kind='token', *, C=1.0, penalty='l2', class_weight=None,
                   neutralized=False, min_df=2, max_features=100_000, seed=42):
    if kind not in {'token', 'char'}:
        raise ValueError('kind must be token or char')
    settings = dict(preprocessor=normalize_neutralized if neutralized else normalize_code,
                    lowercase=False, min_df=min_df, max_features=max_features,
                    sublinear_tf=True, smooth_idf=True, norm='l2', dtype=np.float32)
    if kind == 'token':
        vectorizer = TfidfVectorizer(tokenizer=code_tokens, token_pattern=None,
                                    ngram_range=(1, 2), **settings)
    else:
        vectorizer = TfidfVectorizer(analyzer='char', ngram_range=(3, 5), **settings)
    classifier = LogisticRegression(C=C, penalty=penalty, class_weight=class_weight,
                                    solver='liblinear', max_iter=2000,
                                    random_state=seed)
    return Pipeline([('tfidf', vectorizer), ('classifier', classifier)])
