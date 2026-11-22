import sys
sys.path.insert(0, r'D:\quant') # 把项目根目录 D:\quant 加进模块搜索路径，用于获取

import time
import pandas as pd
import tushare as ts
from config import TUSHARE_TOKEN

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api(TUSHARE_TOKEN)

# 获得成分股列表
df = pro.index_weight(index_code='000300.SH', start_date='20211001', end_date='20260930')
stocks = df[df['trade_date'] == df['trade_date'].max()]['con_code'].tolist()
print('成分股数量:', len(stocks))

'''
# 先看看一支股能不能跑通
code = stocks[0]
daily = ts.pro_bar(ts_code=code, adj='qfq', start_date='20230101', end_date='20231023') # 日线
basic = pro.daily_basic(ts_code=code, start_date='20230101', end_date='20231023', fields='ts_code,trade_date,total_mv,turnover_rate') # 市值和换手率

print('日线:', daily.shape)
print('市值/换手率:', basic.shape)
print(daily.head())
print(basic.head())
'''

# 下面获取全部300支股票的日线、市值和换手率
daily_list = []
basic_list = []

for code in stocks:
    d = ts.pro_bar(ts_code=code, adj='qfq', start_date='20211001', end_date='20260930')
    b = pro.daily_basic(ts_code=code, start_date='20211001', end_date='20260930', fields='ts_code,trade_date,total_mv,turnover_rate')
    if d is not None:
        daily_list.append(d)
    if b is not None:
        basic_list.append(b)
    time.sleep(0.3) # 控频，防止触发限流

daily = pd.concat(daily_list, ignore_index=True)
basic = pd.concat(basic_list, ignore_index=True)
print('日线总行数：', daily.shape)
print(daily.head())
print('市值/换手率总行数', basic.shape)
print(basic.head())

# 合并：以 (股票代码, 日期) 为键，把市值/换手率拼到日线旁边
raw = daily.merge(basic, on=['ts_code', 'trade_date'], how='left')

# 存盘
raw.to_csv(r'D:\quant\data\raw\raw.csv', index=False)
print('最终数据数量：', raw.shape)
print(raw.head())