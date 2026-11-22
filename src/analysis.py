import pandas as pd

# 读因子表
df = pd.read_csv(r'D:\quant\data\processed\factors.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 算未来20日收益
df['fwd_ret'] = df.groupby('ts_code')['close'].shift(-20) / df['close'] - 1

# 每个交易日横截面算 Rank IC
factors = ['momentum', 'reversal', 'low_vol', 'size', 'turnover']

for f in factors:
    ic = df.groupby('trade_date').apply(
        lambda x: x[f].rank().corr(x['fwd_ret'].rank())  
    )
    print(f'{f}: IC均值={ic.mean():.4f}, IC_IR={ic.mean()/ic.std():.3f}, '
          f'IC>0占比={(ic>0).mean():.2%}')

# 计算各个因子之间的相关性
factors = ['momentum', 'reversal', 'low_vol', 'size', 'turnover']
print(df[factors].corr(method='pearson'))   

