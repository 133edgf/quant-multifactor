import sys
sys.path.insert(0, r'D:\quant')

import pandas as pd
import numpy as np
import tushare as ts
from config import TUSHARE_TOKEN

# === 临时拉取沪深300指数（不存本地）===
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api(TUSHARE_TOKEN)
idx = pro.index_daily(ts_code='000300.SH', start_date='20211001', end_date='20260930')
idx['trade_date'] = idx['trade_date'].astype(str)
idx_price = idx.set_index('trade_date')['close']

# === 读入打分后的因子表 ===
df = pd.read_csv(r'D:\quant\data\processed\scored.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)
df['trade_date'] = df['trade_date'].astype(str)

# 1. 确定调仓日
df['ym'] = df['trade_date'].str[:6]
rebalance_dates = sorted(df.groupby('ym')['trade_date'].max().tolist())
print('调仓次数:', len(rebalance_dates))

# 2. 逐期回测
N = 50
port_nav = [1.0]
base_nav = [1.0]
records = []

for i in range(len(rebalance_dates) - 1):
    t = rebalance_dates[i]
    t_next = rebalance_dates[i + 1]

    day = df[df['trade_date'] == t]
    top = day.nlargest(N, 'score')
    selected = top['ts_code'].tolist()

    price_t = day.set_index('ts_code')['close']
    price_next = df[df['trade_date'] == t_next].set_index('ts_code')['close']

    # 组合收益（等权）
    ret = (price_next.reindex(selected) / price_t.reindex(selected) - 1).mean()
    # 基准收益（沪深300指数）
    base_ret = idx_price[t_next] / idx_price[t] - 1

    port_nav.append(port_nav[-1] * (1 + ret))
    base_nav.append(base_nav[-1] * (1 + base_ret))
    records.append({'date': t, 'port_ret': ret, 'base_ret': base_ret})

# 3. 绩效指标
result = pd.DataFrame(records)
result['port_nav'] = port_nav[1:]
result['base_nav'] = base_nav[1:]

years = len(result) / 12
ann_port = result['port_nav'].iloc[-1] ** (1/years) - 1
ann_base = result['base_nav'].iloc[-1] ** (1/years) - 1
sharpe = result['port_ret'].mean() / result['port_ret'].std() * np.sqrt(12)
result['peak'] = result['port_nav'].cummax()
result['dd'] = result['port_nav'] / result['peak'] - 1

print(f'策略年化: {ann_port:.2%}')
print(f'基准年化(沪深300): {ann_base:.2%}')
print(f'超额年化: {ann_port - ann_base:.2%}')
print(f'夏普比率: {sharpe:.2f}')
print(f'最大回撤: {result["dd"].min():.2%}')

result.to_csv(r'D:\quant\data\processed\backtest_result.csv', index=False)
