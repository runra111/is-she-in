"""MSPB 2.0 (Zenodo 21499431, CC BY 4.0) -> one row per colony and day around each inspection.
state 0 = beekeeper confirmed eggs / 'ok'; 1 = no eggs, no laying queen, queenless, drone- or worker-laying; other notes are left out."""
import pandas as pd, numpy as np
HZ = [f'hz_{122.0703125 + i * 30.517578125}' for i in range(16)]
rows = []; insp = []
y = pd.read_excel('data/mspb/d34/D3_D4/D3/D3_phenotypic_data.xlsx', sheet_name='Raw Data')
dates = {'June 16th': '2021-06-16', 'June 28th': '2021-06-28', 'June 29th': '2021-06-29', 'July 12th or 13th': None, 'July 26th': '2021-07-26', 'August 9th': '2021-08-09', 'August 23rd': '2021-08-23', 'September 14th': '2021-09-14'}
for _, r in y.iterrows():
    if str(r['Brood chamber']) == 'nan': continue
    for k, d in dates.items():
        v = str(r['eggs present ' + k]).lower(); d = d or ('2021-07-12' if r['Apiary'] == 'Dubuc' else '2021-07-13')
        s = 1 if v.startswith('no') and v != 'not noted' or 'workers' in v else 0 if v.startswith('yes') and 'new' not in v else None
        if s is not None: insp.append(('2021', f"21-{r['Hive']}", r['Apiary'], str(200000 + int(float(r['Brood chamber']))), d, s, v))
x = pd.read_excel('data/mspb/d56/D5_D6/D5_D6_phenotypic_data.xlsx', sheet_name='Colonies inspection', header=None)
ds = [str(pd.to_datetime(a).date()) for a in x.iloc[1, 8:22]] if not isinstance(x.iloc[2, 8], str) else [str(pd.to_datetime(a).date()) for a in x.iloc[1, 8:22]] if ',' in str(x.iloc[1, 8]) else [str(pd.to_datetime(a).date()) for a in x.iloc[2, 8:22]]
for i in range(2, len(x)):
    r = x.iloc[i]; tag = str(r[4]).split('.')[0].lstrip('0')
    if not tag.isdigit(): continue
    for d, v in zip(ds, r[8:22]):
        v = str(v).lower(); s = 1 if any(k in v for k in ('no egg', 'drone laying', 'queen less')) else 0 if v.startswith('ok') else None
        if s is not None: insp.append(('2022', f'22-{r[0]}', r[1], tag, d, s, v))
I = pd.DataFrame(insp, columns='season colony apiary tag date state note'.split())
a = pd.read_csv('data/mspb/d34/D3_D4/D3/D3_sensor_data.csv', usecols=['published_at', 'tag_number', 'temperature'] + HZ, low_memory=False); a['t'] = pd.to_datetime(a.published_at, utc=True, format='mixed')
b = pd.read_pickle('data/mspb/d56/clean.pkl'); b['t'] = pd.to_datetime(b.index, utc=True)
S = pd.concat([a[['t', 'tag_number', 'temperature'] + HZ].assign(season='2021'), b[['t', 'tag_number', 'temperature'] + HZ].assign(season='2022')]); S['tag'] = S.tag_number.astype(str).str.split('.').str[0].str.lstrip('0')
S[HZ] = S[HZ].astype(float); S = S[S.tag.isin(set(I.tag))].dropna(subset=HZ); S = S[(S[HZ].abs().sum(axis=1) > 1)]
S['local'] = S.t - pd.Timedelta(hours=4); S['date'] = S.local.dt.strftime('%Y-%m-%d'); S['hour'] = S.local.dt.hour
S['part'] = np.where((S.hour >= 22) | (S.hour < 5), 'night', np.where((S.hour >= 9) & (S.hour < 17), 'day', 'edge'))
D = S.groupby(['season', 'tag', 'date', 'part'])[HZ + ['temperature']].median(); D['n'] = S.groupby(['season', 'tag', 'date', 'part']).size(); D = D.reset_index(); D = D[D.n >= 4]
out = []
for r in I.itertuples():
    d0 = pd.Timestamp(r.date); days = [str((d0 - pd.Timedelta(days=k)).date()) for k in range(0, 4)]       # the inspection day and three days before
    q = D[(D.season == r.season) & (D.tag == r.tag) & D.date.isin(days)]
    for p in ('night', 'day'):
        z = q[q.part == p]
        if len(z): out.append((r.season, r.colony, r.apiary, r.date, r.state, p, len(z), *z[HZ].mean(), z.temperature.mean()))
T = pd.DataFrame(out, columns=['season', 'colony', 'apiary', 'date', 'state', 'part', 'ndays'] + HZ + ['temperature']); T.to_pickle('data/mspb_table.pkl')
print(I.groupby('season').state.value_counts()); print(T.groupby(['season', 'part', 'state']).colony.agg(['size', 'nunique']))
P = I[I.state == 1]; print(P.assign(rows=[((T.colony == r.colony) & (T.date == r.date)).sum() for r in P.itertuples()]).drop(columns='season').to_string())
