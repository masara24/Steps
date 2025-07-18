import efinance as ef

f = True # means fund
f = False # 更新这个地方
#qh = ef.stock.get_quote_history(code, klt=1)
#1 : 分钟 5 : 5 分钟 15 : 15 分钟 30 : 30 分钟 60 : 60 分钟 101 : 日 102 : 周 103 : 月
if f:     
    code = '014143'
    qh = ef.fund.get_quote_history(code)[::-1].reset_index(drop=True)
    qh.rename(columns={'单位净值':'收盘',   '累计净值':'累计'}, inplace=True)
else:
    code = 'unh'
    qh = ef.stock.get_quote_history(code)
head = (qh.columns.values.tolist())
day = '2025-01-01' # 更新这个地方
ns = qh.copy()
ns = (qh.loc[qh['日期']>day]) 

#ns['涨跌幅'] = ns['涨跌幅'].apply(lambda x: str(x) + '%') # add percent
history_df = ns[['日期', '收盘']].copy()
history_df.rename(columns={'日期': 'date', '收盘': 'close'}, inplace=True)

initial_cash = 100000  # 初始资金
commission_rate = 0.0001  # 交易佣金率
min_commission = 5  # 交易最低佣金
short_window = 15 # 短期均线窗口大小
long_window = 60 # 长期均线窗口大小

# 计算短期均线
history_df['short_mavg'] = history_df['close'].rolling(window=short_window, min_periods=1).mean()
# 计算长期均线
history_df['long_mavg'] = history_df['close'].rolling(window=long_window, min_periods=1).mean()
import numpy as np
# 初始化交易信号字段
history_df['signal'] = 0
# 将所有短期均线突破长期均线的交易日，交易信号标记为1
history_df.loc[short_window:, 'signal'] = np.where(
    history_df.loc[short_window:, 'short_mavg'] > history_df.loc[short_window:, 'long_mavg'], 
    1, 
    0
)
# 通过差分运算，辅助计算交易时机
history_df['positions'] = history_df['signal'].diff()

cash = initial_cash # 资金
total_shares = 0  # 持仓股数
portfolio_value = []  # 记录每日账户总值
total_commission = 0 # 记录累计佣金支出

# 执行交易模拟过程
for row in history_df.itertuples():
    # 当出现买入信号时
    if row.positions == 1:
        num_shares = cash // row.close  # 计算本次可买入的股数
        total_commission += max(min_commission, commission_rate * num_shares * row.close)  # 累加本次交易佣金
        cash -= num_shares * row.close  # 更新最新资金量
        total_shares += num_shares  # 更新最新持股数量

    # 当出现卖出信号，且存在有效持仓时，假设全部卖出
    elif row.positions == -1 and total_shares > 0:
        total_commission += max(min_commission, commission_rate * total_shares * row.close)  # 计算本次交易佣金
        cash += total_shares * row.close # 更新最新资金量
        total_shares = 0  # 更新最新持股数量

    # 计算每日的账户总值
    portfolio_value.append(cash + total_shares * row.close)

# 添加账户总值字段
history_df['portfolio_value'] = portfolio_value

head = (history_df.columns.values.tolist())
#ns = ss[(ss['日期'] > date) & (ss['日期'] < date2)] 
v = history_df[['date', 'portfolio_value']].values.tolist()
c = (history_df[['date', 'close']].values.tolist())
s = (history_df[['date', 'short_mavg']].values.tolist())
l = (history_df[['date', 'long_mavg']].values.tolist())
t = history_df.to_html(classes="table")

html = '''<html>
<head>
<meta charset="gbk" />
<title>Highcharts table</title>
<script src="https://code.highcharts.com/stock/highstock.js"></script>

<script src="https://code.highcharts.com/modules/accessibility.js"></script>
</head>
<body><center>
<div id="container"></div>
<h4>''' + code + '''</h4>
<table>''' + t + '''</table> 
<script language="JavaScript">
(async () => {

    Highcharts.stockChart('container', {

        chart: {
            height: document.body.clientHeight - 278,
        },

        title: {
            text: 'Portfolio and Close',
            //align: 'left'
        },
        rangeSelector: {
            selected: -1
        },
        yAxis: [{
            title: {
                text: 'Portfolio'
            },
            height: '50%'
        }, {
            title: {
                text: 'Close'
            },
            top: '50%',
            height: '50%',
            offset: 0
        }],
        plotOptions: {
            series: {
                marker: {
                    enabled: false,
                    states: {
                        hover: {
                            enabled: false
                        }
                    }
                }
            },
            column: {
                negativeColor: 'red',
                states: {
                    hover:{
                        color: 'blue',
                    }
                }
            },
        },

       series: [{
            type: 'column',
            name: 'Portfolio',
            data: ''' + str(v) + ''',
            tooltip: {
        headerFormat: '<span style="font - size:10px">{point.key}</span><table>',
        pointFormat: '<tr><td style="color:{ series.color}; padding: 0">{series.name}: </td>' + '<td style="padding:0"><b>{point.y:.1f} $</b></td></tr>',
        footerFormat: '</table>',
        shared: true,
        useHTML: true
    },

        }, {
            color: 'orange',
            name: 'close',
            data: ''' + str(c) + ''',
            yAxis: 1,
            tooltip: {
                valueDecimals: 2,
            }
        }, {
            color: 'yellow',
            name: 'short',
            data: ''' + str(s) + ''',
            yAxis: 1,
            tooltip: {
                valueDecimals: 2,
            }
        }, {
            color: 'grey',
            name: 'long',
            data: ''' + str(l) + ''',
            yAxis: 1,
            tooltip: {
                valueDecimals: 2,
            }
        }]
    });
})();

</script>
</center></body>
</html>'''

with open(f'{code}.html', 'w') as f: f.write(html)

import os 
os.startfile(f'{code}.html')