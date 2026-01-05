// 显示标签页
function showTab(tabName) {
    // 隐藏所有标签内容
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // 移除所有按钮的活动状态
    document.querySelectorAll('.tab-btn').forEach(btn => {
        btn.classList.remove('active');
    });
    
    // 显示选中的标签内容
    document.getElementById(tabName + '-tab').classList.add('active');
    
    // 设置按钮活动状态
    event.target.classList.add('active');
    
    // 根据标签加载数据
    if (tabName === 'single') {
        loadSingleIndicator();
    } else if (tabName === 'correlation') {
        loadCorrelation();
    } else if (tabName === 'statistics') {
        loadStatistics();
    }
}

// 指标名称映射（仅包含数据表格中显示的字段）
const indicatorNames = {
    // 睡眠指标
    'sleep_duration': '睡眠时长(小时)',
    // 运动指标
    'physical_activity': '体力活动(分钟，0-120)',
    // 营养指标
    'nutrition_score': '营养评分',
    // 其他健康指标
    'stress_level': '压力水平',
    'mindfulness': '正念',
    'water_intake': '水分摄入(升)',
    'bmi': '体重指数',
    'alcohol': '酒精(单位)',
    'smoking': '吸烟(支)',
    'overall_health_score': '总体健康评分'
};

// 获取默认日期范围（最近7天）
function getDefaultDateRange() {
    const today = new Date();
    const sevenDaysAgo = new Date();
    sevenDaysAgo.setDate(today.getDate() - 6);  // 最近7天（包括今天）
    
    const formatDate = (date) => {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    };
    
    return {
        start: formatDate(sevenDaysAgo),
        end: formatDate(today)
    };
}

// 加载单指标趋势
function loadSingleIndicator() {
    const indicator = document.getElementById('single-indicator').value;
    const indicator2 = document.getElementById('single-indicator2').value;
    let startDate = document.getElementById('single-start-date').value;
    let endDate = document.getElementById('single-end-date').value;
    
    // 如果没有设置日期，使用默认的最近7天
    if (!startDate || !endDate) {
        const defaultRange = getDefaultDateRange();
        if (!startDate) startDate = defaultRange.start;
        if (!endDate) endDate = defaultRange.end;
    }
    
    // 加载主指标
    let url = `/analysis/single_indicator?indicator=${indicator}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderSingleChart(data.data, indicatorNames[data.indicator], 'single-chart');
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
        });
    
    // 如果选择了对比指标，加载第二个图表
    if (indicator2) {
        let url2 = `/analysis/single_indicator?indicator=${indicator2}`;
        if (startDate) url2 += `&start_date=${startDate}`;
        if (endDate) url2 += `&end_date=${endDate}`;
        
        fetch(url2)
            .then(response => response.json())
            .then(data => {
                if (data.success) {
                    renderSingleChart(data.data, indicatorNames[data.indicator], 'single-chart2');
                }
            })
            .catch(error => {
                console.error('加载对比数据失败:', error);
            });
    } else {
        // 清空第二个图表
        const chart2 = echarts.init(document.getElementById('single-chart2'));
        chart2.clear();
    }
}

// 渲染单指标图表
function renderSingleChart(data, indicatorName, chartId = 'single-chart') {
    const chart = echarts.init(document.getElementById(chartId));
    
    if (data.length === 0) {
        chart.setOption({
            title: {
                text: '暂无数据',
                left: 'center',
                top: 'center',
                textStyle: {
                    fontSize: 16,
                    color: '#999'
                }
            }
        });
        return;
    }
    
    // 格式化日期显示（只显示月-日）
    const formatDate = (dateStr) => {
        if (!dateStr) return '';
        const date = new Date(dateStr);
        if (isNaN(date.getTime())) return dateStr;
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${month}-${day}`;
    };
    
    // 格式化数值显示
    const formatValue = (value) => {
        if (value === null || value === undefined) return '-';
        if (typeof value === 'number') {
            // 如果是很大的数字（可能是ID），返回空
            if (value > 1000000) return '-';
            return value.toFixed(2);
        }
        return value;
    };
    
    // 优化标题文本
    let titleText = indicatorName.replace('(小时)', '').replace('(升)', '').replace('(单位)', '').replace('(支)', '') + '趋势';
    
    const option = {
        title: {
            text: titleText,
            left: 'center',
            top: 15,
            textStyle: {
                fontSize: 18,
                fontWeight: 'bold',
                color: '#2c3e50'
            },
            padding: [5, 0]
        },
        tooltip: {
            trigger: 'axis',
            backgroundColor: 'rgba(50, 50, 50, 0.9)',
            borderColor: 'rgba(255, 255, 255, 0.2)',
            borderWidth: 1,
            textStyle: {
                color: '#fff',
                fontSize: 12
            },
            formatter: function(params) {
                if (!params || !params[0]) return '';
                const param = params[0];
                const date = formatDate(param.axisValue);
                const value = formatValue(param.value);
                return `${date}<br/>${param.seriesName}: ${value}`;
            }
        },
        grid: {
            top: 70,
            left: '12%',
            right: '8%',
            bottom: '20%',
            containLabel: true
        },
        xAxis: {
            type: 'category',
            name: '日期',
            nameLocation: 'middle',
            nameGap: 30,
            nameTextStyle: {
                fontSize: 12,
                color: '#666'
            },
            data: data.map(d => formatDate(d.date)),
            boundaryGap: false,
            axisLabel: {
                fontSize: 11,
                color: '#666',
                rotate: 0,  // 不旋转，使用格式化后的短日期
                interval: 0,
                formatter: function(value) {
                    return value;
                }
            },
            axisLine: {
                lineStyle: {
                    color: '#e0e0e0'
                }
            },
            splitLine: {
                show: false
            }
        },
        yAxis: {
            type: 'value',
            name: indicatorName,
            nameLocation: 'middle',
            nameGap: 60,
            nameTextStyle: {
                fontSize: 12,
                color: '#666'
            },
            axisLabel: {
                fontSize: 11,
                color: '#666',
                formatter: function(value) {
                    return formatValue(value);
                }
            },
            axisLine: {
                lineStyle: {
                    color: '#e0e0e0'
                }
            },
            splitLine: {
                lineStyle: {
                    color: '#f0f0f0',
                    type: 'dashed'
                }
            }
        },
        series: [{
            name: indicatorName,
            type: 'line',
            data: data.map(d => {
                const val = d.value;
                // 过滤掉异常大的值（可能是ID）
                if (val && typeof val === 'number' && val > 1000000) {
                    return null;
                }
                return val;
            }),
            smooth: true,
            lineStyle: {
                color: '#3498db',
                width: 3
            },
            itemStyle: {
                color: '#3498db',
                borderWidth: 2,
                borderColor: '#fff'
            },
            symbol: 'circle',
            symbolSize: 6,
            areaStyle: {
                color: {
                    type: 'linear',
                    x: 0,
                    y: 0,
                    x2: 0,
                    y2: 1,
                    colorStops: [{
                        offset: 0,
                        color: 'rgba(52, 152, 219, 0.4)'
                    }, {
                        offset: 1,
                        color: 'rgba(52, 152, 219, 0.05)'
                    }]
                }
            }
        }]
    };
    
    chart.setOption(option);
}

// 加载关联分析
function loadCorrelation() {
    const indicator1 = document.getElementById('corr-indicator1').value;
    const indicator2 = document.getElementById('corr-indicator2').value;
    let startDate = document.getElementById('corr-start-date').value;
    let endDate = document.getElementById('corr-end-date').value;
    
    // 如果没有设置日期，使用默认的最近7天
    if (!startDate || !endDate) {
        const defaultRange = getDefaultDateRange();
        if (!startDate) startDate = defaultRange.start;
        if (!endDate) endDate = defaultRange.end;
    }
    
    let url = `/analysis/correlation?indicator1=${indicator1}&indicator2=${indicator2}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderCorrelationChart(data.data, indicatorNames[data.indicator1], 
                                      indicatorNames[data.indicator2], data.correlation);
                // 渲染第二个图表：双指标趋势对比
                renderCorrelationTrendChart(indicator1, indicator2, startDate, endDate);
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
        });
}

// 渲染关联分析趋势对比图
function renderCorrelationTrendChart(indicator1, indicator2, startDate, endDate) {
    // 同时加载两个指标的数据
    Promise.all([
        fetch(`/analysis/single_indicator?indicator=${indicator1}&start_date=${startDate}&end_date=${endDate}`)
            .then(r => r.json()),
        fetch(`/analysis/single_indicator?indicator=${indicator2}&start_date=${startDate}&end_date=${endDate}`)
            .then(r => r.json())
    ]).then(([data1, data2]) => {
        if (data1.success && data2.success) {
            const chart = echarts.init(document.getElementById('correlation-chart2'));
            
            // 合并日期，确保两个数据集使用相同的日期轴
            const dates = [...new Set([...data1.data.map(d => d.date), ...data2.data.map(d => d.date)])].sort();
            
            const values1 = dates.map(date => {
                const item = data1.data.find(d => d.date === date);
                return item ? item.value : null;
            });
            
            const values2 = dates.map(date => {
                const item = data2.data.find(d => d.date === date);
                return item ? item.value : null;
            });
            
            const option = {
                title: {
                    text: indicatorNames[indicator1] + ' vs ' + indicatorNames[indicator2] + ' 趋势对比',
                    left: 'center'
                },
                tooltip: {
                    trigger: 'axis'
                },
                legend: {
                    data: [indicatorNames[indicator1], indicatorNames[indicator2]],
                    top: 30
                },
                xAxis: {
                    type: 'category',
                    data: dates,
                    boundaryGap: false
                },
                yAxis: [
                    {
                        type: 'value',
                        name: indicatorNames[indicator1],
                        position: 'left'
                    },
                    {
                        type: 'value',
                        name: indicatorNames[indicator2],
                        position: 'right'
                    }
                ],
                series: [
                    {
                        name: indicatorNames[indicator1],
                        type: 'line',
                        data: values1,
                        smooth: true,
                        itemStyle: { color: '#3498db' },
                        yAxisIndex: 0
                    },
                    {
                        name: indicatorNames[indicator2],
                        type: 'line',
                        data: values2,
                        smooth: true,
                        itemStyle: { color: '#e74c3c' },
                        yAxisIndex: 1
                    }
                ]
            };
            
            chart.setOption(option);
        }
    }).catch(error => {
        console.error('加载趋势对比数据失败:', error);
    });
}

// 渲染关联分析图表
function renderCorrelationChart(data, indicator1Name, indicator2Name, correlation) {
    const chart = echarts.init(document.getElementById('correlation-chart'));
    
    if (data.length === 0) {
        chart.setOption({
            title: {
                text: '暂无数据',
                left: 'center',
                top: 'center'
            }
        });
        return;
    }
    
    // 按健康状态分组
    const statusGroups = {};
    data.forEach(d => {
        const status = d.health_status || 'Unknown';
        if (!statusGroups[status]) {
            statusGroups[status] = [];
        }
        statusGroups[status].push([d.x, d.y]);
    });
    
    const series = Object.keys(statusGroups).map(status => ({
        name: status,
        type: 'scatter',
        data: statusGroups[status],
        symbolSize: 8
    }));
    
    const option = {
        title: {
            text: indicator1Name + ' vs ' + indicator2Name,
            left: 'center'
        },
        tooltip: {
            trigger: 'item',
            formatter: function(params) {
                return params.seriesName + '<br/>' +
                       indicator1Name + ': ' + params.value[0] + '<br/>' +
                       indicator2Name + ': ' + params.value[1];
            }
        },
        legend: {
            data: Object.keys(statusGroups),
            top: 30
        },
        xAxis: {
            type: 'value',
            name: indicator1Name
        },
        yAxis: {
            type: 'value',
            name: indicator2Name
        },
        series: series
    };
    
    chart.setOption(option);
    
    // 显示相关系数
    const infoDiv = document.getElementById('correlation-info');
    if (correlation !== null && !isNaN(correlation)) {
        const strength = Math.abs(correlation);
        let strengthText = '';
        if (strength > 0.7) strengthText = '强相关';
        else if (strength > 0.4) strengthText = '中等相关';
        else strengthText = '弱相关';
        
        infoDiv.innerHTML = `
            <h4>相关性分析结果</h4>
            <p><strong>相关系数:</strong> ${correlation.toFixed(4)}</p>
            <p><strong>相关强度:</strong> ${strengthText}</p>
            <p>相关系数范围在 -1 到 1 之间，绝对值越大表示相关性越强。</p>
        `;
    } else {
        infoDiv.innerHTML = '<p>无法计算相关系数（数据点不足）</p>';
    }
}

// 加载统计分析
function loadStatistics() {
    let startDate = document.getElementById('stats-start-date').value;
    let endDate = document.getElementById('stats-end-date').value;
    
    // 如果没有设置日期，使用默认的最近7天
    if (!startDate || !endDate) {
        const defaultRange = getDefaultDateRange();
        if (!startDate) startDate = defaultRange.start;
        if (!endDate) endDate = defaultRange.end;
    }
    
    let url = '/analysis/statistics';
    if (startDate) url += `?start_date=${startDate}`;
    if (endDate) url += (startDate ? '&' : '?') + `end_date=${endDate}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderStatistics(data.statistics, data.total_records);
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
        });
}

// 渲染统计分析
function renderStatistics(stats, totalRecords) {
    const contentDiv = document.getElementById('statistics-content');
    
    // 数据概览卡片
    let html = `
    <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(250px, 1fr)); gap: 20px; margin-bottom: 20px;">
        <div style="background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); padding: 25px; border-radius: 12px; box-shadow: 0 4px 15px rgba(102, 126, 234, 0.3); color: white;">
            <div style="font-size: 0.9rem; opacity: 0.9; margin-bottom: 8px;">总记录数</div>
            <div style="font-size: 2.5rem; font-weight: bold; margin-bottom: 5px;">${totalRecords}</div>
            <div style="font-size: 0.85rem; opacity: 0.8;">条数据记录</div>
        </div>
    </div>`;
    
    // 健康状态分布 - 独立的卡片，图表和表格居中显示
    if (stats.health_status_distribution) {
        html += `
        <div style="background: white; padding: 30px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); margin-bottom: 20px; width: 100%; box-sizing: border-box;">
            <div style="display: flex; align-items: center; justify-content: center; margin-bottom: 30px; padding-bottom: 15px; border-bottom: 2px solid #f0f0f0;">
                <div style="width: 4px; height: 24px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 2px; margin-right: 12px;"></div>
                <h3 style="margin: 0; color: #2c3e50; font-size: 1.3rem; font-weight: 600;">健康状态分布</h3>
            </div>
            <div style="width: 100%; display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 30px;">
                <div id="health-status-chart" style="width: 100%; max-width: 450px; height: 350px; box-sizing: border-box; margin: 0 auto;"></div>
                <div style="width: 100%; max-width: 400px; box-sizing: border-box; margin: 0 auto; display: flex; justify-content: center;">
                    <table class="statistics-table" style="width: 100%; max-width: 100%; margin: 0 auto; table-layout: fixed;">
                        <thead>
                            <tr>
                                <th style="width: 40%; text-align: center;">健康状态</th>
                                <th style="width: 30%; text-align: center;">记录数</th>
                                <th style="width: 30%; text-align: center;">占比</th>
                            </tr>
                        </thead>
                        <tbody>`;
        
        const total = Object.values(stats.health_status_distribution).reduce((a, b) => a + b, 0);
        Object.entries(stats.health_status_distribution).forEach(([status, count]) => {
            const percentage = ((count / total) * 100).toFixed(2);
            const statusText = status === 'Good' ? '良好' : status === 'Average' ? '一般' : status === 'Poor' ? '较差' : status;
            const statusColor = status === 'Good' ? '#27ae60' : status === 'Average' ? '#f39c12' : '#e74c3c';
            html += `
            <tr>
                <td style="word-break: break-word; text-align: center; padding: 12px 8px;">
                    <span style="display: inline-block; width: 10px; height: 10px; border-radius: 50%; background: ${statusColor}; margin-right: 6px; vertical-align: middle;"></span>
                    ${statusText}
                </td>
                <td style="font-weight: 600; text-align: center; padding: 12px 8px;">${count}</td>
                <td style="color: ${statusColor}; font-weight: 600; text-align: center; padding: 12px 8px;">${percentage}%</td>
            </tr>`;
        });
        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        </div>`;
    }
    
    // 指标统计表格 - 独立的卡片
    html += `
    <div style="background: white; padding: 20px; border-radius: 12px; box-shadow: 0 2px 10px rgba(0,0,0,0.08); margin-bottom: 20px; width: 100%; box-sizing: border-box;">
        <div style="display: flex; align-items: center; margin-bottom: 20px; padding-bottom: 15px; border-bottom: 2px solid #f0f0f0;">
            <div style="width: 4px; height: 24px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 2px; margin-right: 12px;"></div>
            <h3 style="margin: 0; color: #2c3e50; font-size: 1.3rem; font-weight: 600;">指标统计</h3>
        </div>
        <div style="overflow-x: auto; width: 100%; -webkit-overflow-scrolling: touch;">
            <table class="statistics-table" style="width: 100%; min-width: 700px;">
                <thead>
                    <tr>
                        <th style="min-width: 120px;">指标</th>
                        <th style="min-width: 90px;">平均值</th>
                        <th style="min-width: 90px;">中位数</th>
                        <th style="min-width: 90px;">最小值</th>
                        <th style="min-width: 90px;">最大值</th>
                        <th style="min-width: 90px;">标准差</th>
                    </tr>
                </thead>
                <tbody>`;
    
    const chartData = [];
    Object.entries(stats).forEach(([key, value]) => {
        if (key !== 'health_status_distribution' && typeof value === 'object' && value.mean !== undefined) {
            html += `
            <tr>
                <td style="font-weight: 500; color: #2c3e50;">${indicatorNames[key] || key}</td>
                <td style="color: #3498db; font-weight: 500;">${value.mean !== null ? value.mean.toFixed(2) : '-'}</td>
                <td>${value.median !== null ? value.median.toFixed(2) : '-'}</td>
                <td style="color: #95a5a6;">${value.min !== null ? value.min.toFixed(2) : '-'}</td>
                <td style="color: #e74c3c; font-weight: 500;">${value.max !== null ? value.max.toFixed(2) : '-'}</td>
                <td style="color: #7f8c8d;">${value.std !== null ? value.std.toFixed(2) : '-'}</td>
            </tr>`;
            
            // 收集图表数据（只显示平均值不为null的指标，最多显示10个）
            if (value.mean !== null && chartData.length < 10) {
                chartData.push({
                    name: indicatorNames[key] || key,
                    value: value.mean
                });
            }
        }
    });
    
    html += `
                </tbody>
            </table>
        </div>
    </div>`;
    
    contentDiv.innerHTML = html;
    
    // 渲染健康状态分布图表
    if (stats.health_status_distribution) {
        renderHealthStatusChart(stats.health_status_distribution);
    }
    
    // 渲染指标平均值柱状图
    renderStatisticsChart(stats, chartData);
}

// 渲染健康状态分布图表
function renderHealthStatusChart(statusDistribution) {
    const chartContainer = document.getElementById('health-status-chart');
    if (!chartContainer) return;
    
    const chart = echarts.init(chartContainer);
    
    const pieData = Object.entries(statusDistribution).map(([status, count]) => {
        let label = status;
        let color = '#3498db';
        if (status === 'Good') {
            label = '良好';
            color = '#27ae60';
        } else if (status === 'Average') {
            label = '一般';
            color = '#f39c12';
        } else if (status === 'Poor') {
            label = '较差';
            color = '#e74c3c';
        }
        return {
            name: label,
            value: count,
            itemStyle: {
                color: color
            }
        };
    });
    
    const option = {
        tooltip: {
            trigger: 'item',
            formatter: '{b}<br/>记录数: {c}<br/>占比: {d}%',
            backgroundColor: 'rgba(255, 255, 255, 0.95)',
            borderColor: '#ddd',
            borderWidth: 1,
            textStyle: {
                color: '#333'
            },
            padding: [10, 15]
        },
        legend: {
            show: false
        },
        series: [{
            name: '健康状态',
            type: 'pie',
            radius: ['45%', '75%'],
            center: ['50%', '50%'],
            avoidLabelOverlap: false,
            itemStyle: {
                borderRadius: 8,
                borderColor: '#fff',
                borderWidth: 3
            },
            label: {
                show: true,
                position: 'outside',
                formatter: '{b}\n{d}%',
                fontSize: 14,
                fontWeight: 500,
                color: '#2c3e50',
                lineHeight: 20
            },
            labelLine: {
                show: true,
                length: 15,
                length2: 10,
                smooth: true
            },
            emphasis: {
                itemStyle: {
                    shadowBlur: 10,
                    shadowOffsetX: 0,
                    shadowColor: 'rgba(0, 0, 0, 0.5)'
                },
                label: {
                    fontSize: 16,
                    fontWeight: 'bold'
                }
            },
            data: pieData
        }]
    };
    
    chart.setOption(option);
}

// 渲染统计分析图表（指标平均值柱状图）
function renderStatisticsChart(stats, chartData) {
    const chartContainer = document.getElementById('statistics-chart');
    if (!chartContainer) return;
    
    const chart = echarts.init(chartContainer);
    
    if (chartData.length > 0) {
        // 显示指标平均值柱状图
        const option = {
            tooltip: {
                trigger: 'axis',
                axisPointer: {
                    type: 'shadow'
                },
                backgroundColor: 'rgba(255, 255, 255, 0.95)',
                borderColor: '#ddd',
                borderWidth: 1,
                textStyle: {
                    color: '#333'
                }
            },
            grid: {
                left: '3%',
                right: '4%',
                bottom: '15%',
                top: '10%',
                containLabel: true
            },
            xAxis: {
                type: 'category',
                data: chartData.map(d => d.name),
                axisLabel: {
                    rotate: 45,
                    interval: 0,
                    fontSize: 12,
                    color: '#666'
                },
                axisLine: {
                    lineStyle: {
                        color: '#e0e0e0'
                    }
                }
            },
            yAxis: {
                type: 'value',
                axisLabel: {
                    fontSize: 12,
                    color: '#666'
                },
                axisLine: {
                    lineStyle: {
                        color: '#e0e0e0'
                    }
                },
                splitLine: {
                    lineStyle: {
                        color: '#f0f0f0',
                        type: 'dashed'
                    }
                }
            },
            series: [{
                name: '平均值',
                type: 'bar',
                data: chartData.map(d => d.value),
                barWidth: '60%',
                itemStyle: {
                    color: new echarts.graphic.LinearGradient(0, 0, 0, 1, [
                        { offset: 0, color: '#667eea' },
                        { offset: 0.5, color: '#764ba2' },
                        { offset: 1, color: '#764ba2' }
                    ]),
                    borderRadius: [4, 4, 0, 0]
                },
                emphasis: {
                    itemStyle: {
                        shadowBlur: 10,
                        shadowOffsetX: 0,
                        shadowColor: 'rgba(102, 126, 234, 0.5)'
                    }
                },
                label: {
                    show: true,
                    position: 'top',
                    fontSize: 11,
                    color: '#666',
                    formatter: '{c}'
                }
            }]
        };
        
        chart.setOption(option);
    } else {
        chart.setOption({
            title: {
                text: '暂无数据',
                left: 'center',
                top: 'center',
                textStyle: {
                    color: '#999',
                    fontSize: 16
                }
            }
        });
    }
}

// 设置默认日期范围（最近7天）
function setDefaultDateRange() {
    const defaultRange = getDefaultDateRange();
    
    // 设置单指标趋势的默认日期
    const singleStartDate = document.getElementById('single-start-date');
    const singleEndDate = document.getElementById('single-end-date');
    if (singleStartDate && singleEndDate) {
        singleStartDate.value = defaultRange.start;
        singleEndDate.value = defaultRange.end;
    }
    
    // 设置关联分析的默认日期
    const corrStartDate = document.getElementById('corr-start-date');
    const corrEndDate = document.getElementById('corr-end-date');
    if (corrStartDate && corrEndDate) {
        corrStartDate.value = defaultRange.start;
        corrEndDate.value = defaultRange.end;
    }
    
    // 设置统计分析的默认日期
    const statsStartDate = document.getElementById('stats-start-date');
    const statsEndDate = document.getElementById('stats-end-date');
    if (statsStartDate && statsEndDate) {
        statsStartDate.value = defaultRange.start;
        statsEndDate.value = defaultRange.end;
    }
}

// 页面加载时设置默认日期（如果页面没有其他初始化逻辑）
// 注意：这个函数可能会被页面中的内联脚本覆盖，所以只在没有其他初始化时执行
if (!window.analysisPageInitialized) {
    document.addEventListener('DOMContentLoaded', function() {
        // 延迟执行，确保页面脚本已经运行
        setTimeout(() => {
            if (typeof setDefaultDateRange === 'function' && typeof loadSingleIndicator === 'function') {
                const activeTab = document.querySelector('.tab-content.active');
                if (activeTab && activeTab.id === 'single-tab') {
                    setDefaultDateRange();
                    loadSingleIndicator();
                }
            }
        }, 500);
    });
}


