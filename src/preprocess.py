import numpy as np
import pandas as pd

# 读因子表
df = pd.read_csv(r'D:\quant\data\processed\factors.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 需要中性化的因子：size 是自变量，不参与
factors = ['momentum', 'reversal', 'low_vol', 'turnover']


# 去极值
def winsorize(s, lower=0.025, upper=0.975):
    lo, hi = s.quantile(lower), s.quantile(upper)
    return s.clip(lo, hi)


# 标准化
def zscore(s):
    return (s - s.mean()) / s.std()


# 第一步：去极值
for f in factors:
    df[f] = df.groupby('trade_date')[f].transform(winsorize)

# 保存原始 log 市值：后面回归和验证都用这一列，不再碰 df['size']
df['mktcap'] = df['size']

# 第二步：市值中性化（横截面回归取残差）
# b = cov(f, mktcap) / var(mktcap)
# 残差 = (f - mean(f)) - b * (mktcap - mean(mktcap))
g = df.groupby('trade_date')
mx = g['mktcap'].transform('mean')
var_x = g['mktcap'].transform(lambda s: ((s - s.mean()) ** 2).mean())

for f in factors:
    my = g[f].transform('mean')
    prod = (df['mktcap'] - mx) * (df[f] - my)   # NaN 会保留
    cov = prod.groupby(df['trade_date']).transform('mean')  # 自动跳过 NaN
    b = cov / var_x
    df[f] = (df[f] - my) - b * (df['mktcap'] - mx)

# 第三步：标准化
for f in factors:
    df[f] = df.groupby('trade_date')[f].transform(zscore)

# 存盘
df.to_csv(r'D:\quant\data\processed\processed_factors_neutral.csv', index=False)

# 验收打印
print('中性化+标准化后各因子统计:')
print(df[factors].describe().loc[['mean', 'std', 'min', 'max']])

print('\n各因子与 mktcap 的横截面相关性（应接近 0）:')
for f in factors:
    c = df.groupby('trade_date').apply(lambda x: x[f].corr(x['mktcap'])).mean()
    print(f'  {f}: {c:+.4f}')
