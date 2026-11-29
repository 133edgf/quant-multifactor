import sys
import time

sys.path.insert(0, r'D:\quant')

import pandas as pd
import tushare as ts
from config import TUSHARE_TOKEN

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api(TUSHARE_TOKEN)

START, END = '20211001', '20260930'

# ===== 1. 拿每个月的最后一个交易日 =====
# 从旧数据 raw.csv 的交易日历里取月末（trade_cal 接口对当前 token 返回空，故改用已有数据）
old = pd.read_csv(r'D:\quant\data\raw\raw.csv', usecols=['trade_date'])
old['trade_date'] = old['trade_date'].astype(str)
month_ends = sorted(old.groupby(old['trade_date'].str[:6])['trade_date'].max())
print('月份数:', len(month_ends), ' 首尾:', month_ends[0], '~', month_ends[-1])

# ===== 2. 逐月拉成分股名单（消除前视 + 幸存者偏差）=====
univ_list = []
for d in month_ends:
    w = pro.index_weight(index_code='000300.SH', trade_date=d)
    if w is not None and len(w):
        univ_list.append(w[['trade_date', 'con_code']])
    time.sleep(0.3)

universe = pd.concat(univ_list, ignore_index=True)
universe.to_csv(r'D:\quant\data\raw\index_weight_history.csv', index=False)
n_unique = universe['con_code'].nunique()
print('成分股记录:', universe.shape, ' 唯一股票数:', n_unique)

# ===== 3. 拉「全部历史成分股」的并集数据 =====
stocks = sorted(universe['con_code'].unique())
daily_list, basic_list = [], []

for i, code in enumerate(stocks):
    d = ts.pro_bar(ts_code=code, adj='qfq', start_date=START, end_date=END)
    b = pro.daily_basic(ts_code=code, start_date=START, end_date=END,
                        fields='ts_code,trade_date,total_mv,turnover_rate')
    if d is not None:
        daily_list.append(d)
    if b is not None:
        basic_list.append(b)
    time.sleep(0.3)
    if (i + 1) % 50 == 0:
        print(f'  已拉 {i + 1}/{len(stocks)} 只')

daily = pd.concat(daily_list, ignore_index=True)
basic = pd.concat(basic_list, ignore_index=True)
raw = daily.merge(basic, on=['ts_code', 'trade_date'], how='left')
raw.to_csv(r'D:\quant\data\raw\raw_all.csv', index=False)
print('最终数据:', raw.shape, ' 股票数:', raw['ts_code'].nunique())
