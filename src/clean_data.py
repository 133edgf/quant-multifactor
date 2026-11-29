import sys
sys.path.insert(0, r'D:\quant') # 把项目根目录 D:\quant 加进模块搜索路径，用于获取

import pandas as pd
import tushare as ts
from config import TUSHARE_TOKEN

ts.set_token(TUSHARE_TOKEN)
pro = ts.pro_api(TUSHARE_TOKEN)

raw = pd.read_csv(r'D:\quant\data\raw\raw_all.csv')

print('行数列数:', raw.shape)                     # 应约 (36万, 13)
print('股票数量:', raw['ts_code'].nunique())       # 应约 300
print('日期范围:', raw['trade_date'].min(), '到', raw['trade_date'].max())

print(raw.head())                                  # 看前几行字段

# 缺失值检查（重点看市值、换手率缺多少）
print('各列缺失数量:')
print(raw[['close', 'total_mv', 'turnover_rate']].isnull().sum())

# 将数据按照股票名称和日期排序
raw = raw.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 处理停牌日
mask = (raw['vol'] == 0) | (raw['amount'] == 0)
print('停牌日数量:', mask.sum())          

raw.loc[mask, ['open', 'high', 'low', 'close']] = None

# 处理ST股
our_stocks = raw['ts_code'].unique()                     
names = pro.stock_basic(fields='ts_code,name')            
our_names = names[names['ts_code'].isin(our_stocks)]       
st_list = our_names[our_names['name'].str.contains('ST', na=False)]
print('股票池中的 ST 股:')
print(st_list)                                             
st_codes = st_list['ts_code'].tolist()
raw = raw[~raw['ts_code'].isin(st_codes)]
print('删除 ST 后:', raw.shape)

# 存盘
raw.to_csv(r'D:\quant\data\processed\clean.csv', index=False)
print('清洗后:', raw.shape)