import pandas as pd

df = pd.read_csv(r'D:\quant\data\processed\processed_factors.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 1. 合成打分：5 个因子 IC 全为负 → 全部取负号，等权平均
df['score'] = -(df['momentum'] + df['reversal'] + df['low_vol']
                + df['size'] + df['turnover']) / 5

# 2. 验证：合成 score 的 IC 应该比单因子都强（这是多因子的价值）
df['fwd_ret'] = df.groupby('ts_code')['close'].shift(-20) / df['close'] - 1

ic = df.groupby('trade_date').apply(
    lambda x: x['score'].rank().corr(x['fwd_ret'].rank())
)
print(f'合成 score: IC均值={ic.mean():.4f}, IC_IR={ic.mean()/ic.std():.3f}, '
      f'IC>0占比={(ic>0).mean():.2%}')

# 存盘
df.to_csv(r'D:\quant\data\processed\scored.csv', index=False)
