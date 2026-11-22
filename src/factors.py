import pandas as pd
import numpy as np

# 读数据
clean = pd.read_csv(r'D:\quant\data\processed\clean.csv')
clean = clean.sort_values(['ts_code', 'trade_date']).reset_index(drop=True)

# 计算 5 个因子
# 因子1：动量（过去20日收益率）
clean['momentum'] = clean.groupby('ts_code')['close'].pct_change(20)

# 因子2：反转（过去5日收益率）
clean['reversal'] = clean.groupby('ts_code')['close'].pct_change(5)

# 因子3：低波动（过去20日收益率的标准差）
clean['ret'] = clean.groupby('ts_code')['close'].pct_change()   # 先算日收益率
clean['low_vol'] = (
    clean.groupby('ts_code')['ret']
         .rolling(20)
         .std()
         .reset_index(level=0, drop=True)
)

# 因子4：规模（对数市值）
clean['size'] = np.log(clean['total_mv'])

# 因子5：换手率（过去20日平均换手率）
clean['turnover'] = (
    clean.groupby('ts_code')['turnover_rate']
         .rolling(20)
         .mean()
         .reset_index(level=0, drop=True)
)

# 存盘
clean.to_csv(r'D:\quant\data\processed\factors.csv', index=False)

# 验证输出
print('总行数:', clean.shape)
print('\n前 10 行：')
print(clean[['ts_code', 'trade_date', 'close',
             'momentum', 'reversal', 'low_vol', 'size', 'turnover']].head(10))

print('\n各因子缺失值数量：')
print(clean[['momentum', 'reversal', 'low_vol', 'size', 'turnover']].isnull().sum())

print('\n各因子描述统计：')
print(clean[['momentum', 'reversal', 'low_vol', 'size', 'turnover']].describe())
