"""Price-prediction model for the Bengaluru house dataset.

The model is trained once (lazily) and cached, instead of being rebuilt
on every web request.  No plotting is done here (plt.show() blocks/crashes
inside a web server).
"""
import os
import threading

import numpy as np
import pandas as pd
from django.conf import settings
from sklearn.linear_model import LinearRegression

CSV_PATH = os.path.join(settings.BASE_DIR, 'static', 'Bengaluru_House_Data.csv')

_lock = threading.Lock()
_cache = {}


def _to_sqft(x):
    """Convert values like '1200', '1133 - 1384' to a float; else None."""
    tokens = str(x).split('-')
    try:
        if len(tokens) == 2:
            return (float(tokens[0]) + float(tokens[1])) / 2
        return float(x)
    except (TypeError, ValueError):
        return None


def _remove_pps_outliers(df):
    parts = []
    for _, subdf in df.groupby('location'):
        m = np.mean(subdf.price_per_sqft)
        st = np.std(subdf.price_per_sqft)
        parts.append(subdf[(subdf.price_per_sqft > (m - st)) &
                           (subdf.price_per_sqft <= (m + st))])
    return pd.concat(parts, ignore_index=True)


def _remove_bhk_outliers(df):
    exclude = []
    for _, location_df in df.groupby('location'):
        bhk_stats = {}
        for bhk, bhk_df in location_df.groupby('bhk'):
            bhk_stats[bhk] = {'mean': np.mean(bhk_df.price_per_sqft),
                              'count': bhk_df.shape[0]}
        for bhk, bhk_df in location_df.groupby('bhk'):
            stats = bhk_stats.get(bhk - 1)
            if stats and stats['count'] > 5:
                exclude.extend(
                    bhk_df[bhk_df.price_per_sqft < stats['mean']].index.values)
    return df.drop(exclude, axis='index')


def _train():
    df = pd.read_csv(CSV_PATH)
    df = df.drop(['area_type', 'society', 'balcony', 'availability'], axis=1)
    df = df.dropna().copy()
    df['bhk'] = df['size'].apply(lambda x: int(str(x).split(' ')[0]))
    df['total_sqft'] = df['total_sqft'].apply(_to_sqft)
    df = df.dropna().copy()
    df['price_per_sqft'] = df['price'] * 100000 / df['total_sqft']
    df['location'] = df['location'].apply(lambda x: x.strip())

    counts = df['location'].value_counts()
    rare = set(counts[counts <= 10].index)
    df['location'] = df['location'].apply(lambda x: 'other' if x in rare else x)

    df = df[~(df.total_sqft / df.bhk < 300)]
    df = _remove_pps_outliers(df)
    df = _remove_bhk_outliers(df)
    df = df[df.bath < df.bhk + 2]

    dummies = pd.get_dummies(df['location'], dtype=float)
    X = pd.concat([df[['total_sqft', 'bath', 'bhk']], dummies], axis=1)
    y = df['price']  # price in Lakh INR
    model = LinearRegression().fit(X, y)
    return {'model': model, 'columns': list(X.columns),
            'locations': set(dummies.columns)}


def get_model():
    if 'model' not in _cache:
        with _lock:
            if 'model' not in _cache:
                _cache.update(_train())
    return _cache


def predict_price(location, sqft, bath, bhk):
    """Return predicted price in Lakh INR (float)."""
    m = get_model()
    location = location.strip()
    if location not in m['locations']:
        location = 'other'
    row = pd.DataFrame(0.0, index=[0], columns=m['columns'])
    row.loc[0, 'total_sqft'] = sqft
    row.loc[0, 'bath'] = bath
    row.loc[0, 'bhk'] = bhk
    if location in row.columns:
        row.loc[0, location] = 1.0
    return float(m['model'].predict(row)[0])


def get_localities():
    """Localities with enough listings to be modelled (cheap; no training)."""
    if 'localities' not in _cache:
        df = pd.read_csv(CSV_PATH, usecols=['location']).dropna()
        counts = df['location'].str.strip().value_counts()
        _cache['localities'] = sorted(counts[counts > 10].index)
    return _cache['localities']
