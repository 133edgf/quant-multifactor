import pandas as pd

# 读因子表
df = pd.read_csv(r'D:\quant\data\processed\factors.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

factors = ['momentum', 'reversal', 'low_vol', 'size', 'turnover']

# 去极值：把超出 [2.5%, 97.5%] 分位的值截断到边界
def winsorize(s, lower=0.025, upper=0.975):
    lo, hi = s.quantile(lower), s.quantile(upper)
    return s.clip(lo, hi)

# 标准化：z-score
def zscore(s):
    return (s - s.mean()) / s.std()

# 对每个因子，按交易日横截面依次做去极值 + 标准化
for f in factors:
    df[f] = df.groupby('trade_date')[f].transform(winsorize)
    df[f] = df.groupby('trade_date')[f].transform(zscore)

# 存盘
df.to_csv(r'D:\quant\data\processed\processed_factors.csv', index=False)

# 验证（标准化后每题均值应≈0、std应≈1）
print('标准化后各因子统计:')
print(df[factors].describe().loc[['mean', 'std', 'min', 'max']])