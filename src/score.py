import pandas as pd

df = pd.read_csv(r'D:\quant\data\processed\processed_factors_neutral.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 中性化后 4 因子合成（size 已剔除）
df['score'] = -(df['momentum'] + df['reversal'] + df['low_vol'] + df['turnover']) / 4

# 验证合成 score 的 IC
df['fwd_ret'] = df.groupby('ts_code')['close'].shift(-20) / df['close'] - 1

ic = df.groupby('trade_date').apply(
    lambda x: x['score'].rank().corr(x['fwd_ret'].rank())
)
print(f'合成 score: IC均值={ic.mean():.4f}, IC_IR={ic.mean()/ic.std():.3f}, '
      f'IC>0占比={(ic>0).mean():.2%}')

# 存盘
df.to_csv(r'D:\quant\data\processed\scored_neutral.csv', index=False)
