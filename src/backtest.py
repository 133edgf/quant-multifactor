import sys
sys.path.insert(0, r'D:\quant')

import pandas as pd
import numpy as np
import tushare as ts
from config import TUSHARE_TOKEN

# 临时拉取沪深300指数
ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api(TUSHARE_TOKEN)
idx = pro.index_daily(ts_code='000300.SH', start_date='20211001', end_date='20260930')
idx['trade_date'] = idx['trade_date'].astype(str)
idx_price = idx.set_index('trade_date')['open']

# 读入打分后的因子表
df = pd.read_csv(r'D:\quant\data\processed\scored_neutral.csv')
df = df.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)
df['trade_date'] = df['trade_date'].astype(str)

# 1. 确定调仓日
df['ym'] = df['trade_date'].str[:6]
rebalance_dates = sorted(df.groupby('ym')['trade_date'].max().tolist())
print('调仓次数:', len(rebalance_dates))

# 读成分股历史，构建「调仓日 -> 当期成分股集合」映射
univ = pd.read_csv(r'D:\quant\data\raw\index_weight_history.csv')
univ['trade_date'] = univ['trade_date'].astype(str)
univ_map = univ.groupby('trade_date')['con_code'].apply(set).to_dict()

all_dates = sorted(df['trade_date'].unique())
pos = {d: i for i, d in enumerate(all_dates)}

def next_date(d):
    i = pos[d]
    return all_dates[i + 1] if i + 1 < len(all_dates) else None

# 2. 逐期回测
N = 50
BUY_COST = 0.0003 + 0.00001 + 0.0010   
SELL_COST = BUY_COST + 0.0005         
port_nav = [1.0]
base_nav = [1.0]
records = []
prev_holdings = set()

for i in range(len(rebalance_dates) - 2):
    t = rebalance_dates[i]
    t_next = rebalance_dates[i + 1]
    buy_date = next_date(t)
    sell_date = next_date(t_next)

    # 选股：t 日收盘后打分，候选池限定为当期成分股
    members = univ_map.get(t, set())
    day = df[(df['trade_date'] == t) & (df['ts_code'].isin(members))]
    candidates = day.nlargest(N, 'score')['ts_code'].tolist()
    if not candidates:
        print(f'警告: {t} 无可用成分股，跳过该期')
        continue

    # 买入：buy_date 开盘价，取不到价（停牌）的剔除
    buy = df[df['trade_date'] == buy_date].set_index('ts_code')['open'].reindex(candidates)
    ok = buy.notna() & (buy > 0)
    selected = buy[ok].index.tolist()
    buy = buy[ok]
    n_dropped = len(candidates) - len(selected)

    # 卖出：sell_date 开盘价
    sell = df[df['trade_date'] == sell_date].set_index('ts_code')['open'].reindex(selected)
    n_sell_nan = int(sell.isna().sum())

    gross = (sell / buy - 1).mean()

    # 基准收益（沪深300指数）
    base_ret = idx_price[sell_date] / idx_price[buy_date] - 1

    if prev_holdings:
        turnover = 1 - len(set(selected) & prev_holdings) / len(selected)
    else:
        turnover = 1.0
    cost = turnover * (BUY_COST + SELL_COST)
    net = gross - cost
   
    port_nav.append(port_nav[-1] * (1 + net))
    base_nav.append(base_nav[-1] * (1 + base_ret))
    records.append({'date': t, 'buy_date': buy_date, 'sell_date': sell_date,
                    'port_ret': net, 'gross_ret': gross, 'base_ret': base_ret,
                    'cost': cost, 'turnover': turnover,
                    'n_dropped': n_dropped, 'n_sell_nan': n_sell_nan})
    prev_holdings = set(selected)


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

result.to_csv(r'D:\quant\data\processed\backtest_result_v2.csv', index=False)


print('--- v2 验收 ---')
print('期数:', len(result))
print('首期:', result.iloc[0]['date'], '→ 买入', result.iloc[0]['buy_date'],
      '→ 卖出', result.iloc[0]['sell_date'])
print('累计剔除(停牌):', int(result['n_dropped'].sum()))
print('卖出端取不到价:', int(result['n_sell_nan'].sum()))

print('平均月度换手率:', f'{result["turnover"].mean():.2%}',
      ' 年化单边换手:', f'{result["turnover"].mean()*12:.1f}倍')
print('成分股匹配失败的调仓日数:', sum(1 for t in rebalance_dates if t not in univ_map))
