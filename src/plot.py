import os

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates

# 全局设置
plt.rcParams['font.sans-serif'] = ['Microsoft YaHei']
plt.rcParams['axes.unicode_minus'] = False

PORT_COLOR = '#C0392B'   # 策略
BASE_COLOR = '#7F8C8D'   # 基准

# 1. 读回测结果（v2：含 T+1 / 成本 / 中性化 / 历史成分股）
df = pd.read_csv(r'D:\quant\data\processed\backtest_result_v2.csv')
df['sell_date'] = pd.to_datetime(df['sell_date'], format='%Y%m%d')
df['buy_date'] = pd.to_datetime(df['buy_date'], format='%Y%m%d')

# 净值对应「持有期终点」= sell_date；首期起点补 nav=1.0
start = pd.DataFrame({'sell_date': [df['buy_date'].iloc[0]],
                      'port_nav': [1.0], 'base_nav': [1.0], 'dd': [0.0]})
plot_df = pd.concat([start, df[['sell_date', 'port_nav', 'base_nav', 'dd']]],
                    ignore_index=True)
plot_df = plot_df.sort_values('sell_date').reset_index(drop=True)

# 2. 重算绩效指标（用于图上标注）
years = len(df) / 12
ann_port = plot_df['port_nav'].iloc[-1] ** (1 / years) - 1
ann_base = plot_df['base_nav'].iloc[-1] ** (1 / years) - 1
sharpe = df['port_ret'].mean() / df['port_ret'].std() * (12 ** 0.5)
mdd = plot_df['dd'].min()

# 3. 画图
fig, (ax1, ax2) = plt.subplots(
    2, 1, figsize=(11, 7), sharex=True,
    gridspec_kw={'height_ratios': [3, 1]}, dpi=150
)

# 上图：累计净值
ax1.plot(plot_df['sell_date'], plot_df['port_nav'],
         color=PORT_COLOR, lw=2, label='多因子策略')
ax1.plot(plot_df['sell_date'], plot_df['base_nav'],
         color=BASE_COLOR, lw=1.5, label='沪深300')
ax1.axhline(1.0, color='gray', lw=0.8, ls='--', alpha=0.5)

info = (f'年化收益  {ann_port:+.2%}\n'
        f'夏普比率  {sharpe:.2f}\n'
        f'最大回撤  {mdd:.2%}')
ax1.text(0.02, 0.76, info, transform=ax1.transAxes, va='top', fontsize=10,
         bbox=dict(boxstyle='round,pad=0.6', facecolor='white',
                   edgecolor='#CCCCCC', alpha=0.9))

ax1.set_ylabel('累计净值')
ax1.set_title('多因子选股策略 vs 沪深300（市值中性化 · 含成本 · 历史成分股）',
              fontsize=13, pad=12)
ax1.legend(loc='upper left', frameon=False, fontsize=10)
ax1.grid(alpha=0.3)
ax1.spines[['top', 'right']].set_visible(False)

# 下图：策略回撤
ax2.fill_between(plot_df['sell_date'], plot_df['dd'], 0,
                 color=PORT_COLOR, alpha=0.3)
ax2.plot(plot_df['sell_date'], plot_df['dd'], color=PORT_COLOR, lw=1)
ax2.yaxis.set_major_formatter(plt.FuncFormatter(lambda v, _: f'{v:.0%}'))
ax2.set_ylabel('回撤')
ax2.set_xlabel('日期')
ax2.grid(alpha=0.3)
ax2.spines[['top', 'right']].set_visible(False)

ax2.xaxis.set_major_locator(mdates.YearLocator())
ax2.xaxis.set_major_formatter(mdates.DateFormatter('%Y'))

# 4. 保存
os.makedirs(r'D:\quant\docs', exist_ok=True)
out_path = r'D:\quant\docs\nav_curve.png'
plt.savefig(out_path, dpi=150, bbox_inches='tight')
plt.close()

# 5. 验收输出
print(f'期数: {len(df)}')
print(f'末期净值: 策略 {plot_df["port_nav"].iloc[-1]:.4f} / 基准 {plot_df["base_nav"].iloc[-1]:.4f}')
print(f'年化: 策略 {ann_port:.2%} / 基准 {ann_base:.2%} / 超额 {ann_port - ann_base:.2%}')
print(f'夏普 {sharpe:.2f}   最大回撤 {mdd:.2%}')
print(f'图已保存: {out_path}')
