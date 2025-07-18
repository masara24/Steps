import efinance as ef
f = False # 更新这个地方
f = True # means fund

#qh = ef.stock.get_quote_history(code, klt=1)
#1 : 分钟 5 : 5 分钟 15 : 15 分钟 30 : 30 分钟 60 : 60 分钟 101 : 日 102 : 周 103 : 月
if f:     
    code = '004643'
    qh = ef.fund.get_quote_history(code)[::-1].reset_index(drop=True)
    qh.rename(columns={'单位净值':'收盘',   '累计净值':'累计'}, inplace=True)
else:
    code = 'unh'
    qh = ef.stock.get_quote_history(code)
head = (qh.columns.values.tolist())

ns = qh[['日期', '收盘', '涨跌幅']].copy()
ns.rename(columns={'日期': 'date', '收盘': 'close', '涨跌幅': 'ratio'}, inplace=True)
day = '2025-01-01' # 更新这个地方
ns = (ns.loc[qh['日期']>day]) 
#ns['成交量'] = ns['成交量'].apply(lambda x: float((x / 100000000))) #除以一个亿


ns['m'+str(5)] = ns['close'].rolling(window=5).mean().fillna(0)
ns['m'+str(10)] = ns['close'].rolling(window=10).mean().fillna(0)

v = ns[['date', 'ratio']].values.tolist()
ha = (ns[['date', 'close']].values.tolist())
print(v, ha)
history_df = ns.copy()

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

a = history_df[['date', 'portfolio_value']].values.tolist()
history_df['ratio'] = history_df['ratio'].apply(lambda x: str(x) + '%') #add percent

t = history_df.to_html(classes="table")

html = '''<html>
<head>
<meta charset="gbk" />
<title>Highcharts trend</title>
<script src="https://code.highcharts.com/stock/highstock.js"></script>
<script src="https://code.highcharts.com/stock/modules/exporting.js"></script>
<script src="https://code.highcharts.com/stock/modules/heikinashi.js"></script>
<script src="https://code.highcharts.com/modules/accessibility.js"></script>
<script src="https://code.highcharts.com/modules/full-screen.js"></script>

<script src="https://code.highcharts.com/stock/indicators/indicators.js"></script>
<script src="https://code.highcharts.com/stock/indicators/ichimoku-kinko-hyo.js"></script>
<script src="https://code.highcharts.com/stock/indicators/bollinger-bands.js"></script>

<style>

@import url("https://code.highcharts.com/css/stocktools/gui.css");
@import url("https://code.highcharts.com/css/annotations/popup.css");

:root {
    --highcharts-neutral-color-3: rgba(0, 0, 0, 0);
}

#container {
    height: 600px;
    min-width: 310px;
}

.highcharts-menu-item-btn {
    filter: brightness(2.1);
}

.highcharts-description {
    margin: 0.3rem 10px;
}

</style>


</head>
<body><center>
<div id="container"></div>
<h3>''' + code + '''</h3>
<table>''' + t + '''</table> 
<script language="JavaScript">
(async () => {

    Highcharts.stockChart('container', {
/*
        chart: {
            height: document.body.clientHeight - 278,
        },
*/
        title: {
            text: 'Ratio and Close',
            //align: 'left'
        },
        rangeSelector: {
            selected: -1
        },
        yAxis: [{
            title: {
                text: 'Ratio'
            },
            height: '25%'
        }, {
            title: {
                text: 'close'
            },
            top: '25%',
            height: '50%',
            offset: 0
       }, {
            title: {
                text: 'trade'
            },
            top: '75%',
            height: '25%',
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
                color: 'green',
                negativeColor: 'red',
            }
        },
        series: [{
            type: 'column',
            name: 'ratio',
            data: ''' + str(v) + ''',

            tooltip: {
                pointFormat: '<b>Volume</b> <span style="color: ' +
                    '{point.labelColor}">{point.y}</span><br/>'
            }

        }, {
            type: 'line',
            id: 'price',
            name: 'close',
            data: ''' + str(ha) + ''',
            color: 'orange',
            yAxis: 1,
            tooltip: {
                valueDecimals: 2,

            }
        }, {
            type: 'bb',
            linkedTo: 'price',
            yAxis: 1,
            bottomLine: {
                styles: {
                    lineColor: 'black'
                }
            },
          }, {


            type: 'line',
            name: 'trade',
            yAxis: 2,
            data: ''' + str(a) + ''',
            color: 'orange',
            
        }]
    });
})();

</script>
</body>
</html>'''

with open(f'{code}.html', 'w') as f: f.write(html)

import os 
os.startfile(f'{code}.html')