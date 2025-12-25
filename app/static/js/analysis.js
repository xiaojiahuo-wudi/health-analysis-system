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

// 指标名称映射
const indicatorNames = {
    'sleep_duration': '睡眠时长(小时)',
    'sleep_quality': '睡眠质量',
    'physical_activity': '运动时长(小时)',
    'steps': '步数',
    'nutrition_score': '营养评分',
    'calories': '卡路里',
    'stress_level': '压力水平',
    'heart_rate': '心率'
};

// 加载单指标趋势
function loadSingleIndicator() {
    const indicator = document.getElementById('single-indicator').value;
    const startDate = document.getElementById('single-start-date').value;
    const endDate = document.getElementById('single-end-date').value;
    
    let url = `/analysis/single_indicator?indicator=${indicator}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderSingleChart(data.data, indicatorNames[data.indicator]);
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
        });
}

// 渲染单指标图表
function renderSingleChart(data, indicatorName) {
    const chart = echarts.init(document.getElementById('single-chart'));
    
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
    
    const option = {
        title: {
            text: indicatorName + '趋势图',
            left: 'center'
        },
        tooltip: {
            trigger: 'axis',
            formatter: function(params) {
                return params[0].axisValue + '<br/>' +
                       params[0].seriesName + ': ' + params[0].value;
            }
        },
        xAxis: {
            type: 'category',
            data: data.map(d => d.date),
            boundaryGap: false
        },
        yAxis: {
            type: 'value',
            name: indicatorName
        },
        series: [{
            name: indicatorName,
            type: 'line',
            data: data.map(d => d.value),
            smooth: true,
            areaStyle: {
                color: {
                    type: 'linear',
                    x: 0,
                    y: 0,
                    x2: 0,
                    y2: 1,
                    colorStops: [{
                        offset: 0, color: 'rgba(52, 152, 219, 0.3)'
                    }, {
                        offset: 1, color: 'rgba(52, 152, 219, 0.1)'
                    }]
                }
            },
            itemStyle: {
                color: '#3498db'
            }
        }]
    };
    
    chart.setOption(option);
}

// 加载关联分析
function loadCorrelation() {
    const indicator1 = document.getElementById('corr-indicator1').value;
    const indicator2 = document.getElementById('corr-indicator2').value;
    const startDate = document.getElementById('corr-start-date').value;
    const endDate = document.getElementById('corr-end-date').value;
    
    let url = `/analysis/correlation?indicator1=${indicator1}&indicator2=${indicator2}`;
    if (startDate) url += `&start_date=${startDate}`;
    if (endDate) url += `&end_date=${endDate}`;
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderCorrelationChart(data.data, indicatorNames[data.indicator1], 
                                      indicatorNames[data.indicator2], data.correlation);
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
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
    const startDate = document.getElementById('stats-start-date').value;
    const endDate = document.getElementById('stats-end-date').value;
    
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
    
    let html = `<h3>数据概览</h3><p>总记录数: ${totalRecords}</p>`;
    
    if (stats.health_status_distribution) {
        html += '<h3 style="margin-top: 20px;">健康状态分布</h3>';
        html += '<table class="statistics-table"><thead><tr><th>健康状态</th><th>记录数</th><th>占比</th></tr></thead><tbody>';
        
        const total = Object.values(stats.health_status_distribution).reduce((a, b) => a + b, 0);
        Object.entries(stats.health_status_distribution).forEach(([status, count]) => {
            const percentage = ((count / total) * 100).toFixed(2);
            html += `<tr><td>${status}</td><td>${count}</td><td>${percentage}%</td></tr>`;
        });
        html += '</tbody></table>';
    }
    
    html += '<h3 style="margin-top: 20px;">指标统计</h3>';
    html += '<table class="statistics-table"><thead><tr><th>指标</th><th>平均值</th><th>中位数</th><th>最小值</th><th>最大值</th><th>标准差</th></tr></thead><tbody>';
    
    Object.entries(stats).forEach(([key, value]) => {
        if (key !== 'health_status_distribution' && typeof value === 'object' && value.mean !== undefined) {
            html += `<tr>
                <td>${indicatorNames[key] || key}</td>
                <td>${value.mean !== null ? value.mean.toFixed(2) : '-'}</td>
                <td>${value.median !== null ? value.median.toFixed(2) : '-'}</td>
                <td>${value.min !== null ? value.min.toFixed(2) : '-'}</td>
                <td>${value.max !== null ? value.max.toFixed(2) : '-'}</td>
                <td>${value.std !== null ? value.std.toFixed(2) : '-'}</td>
            </tr>`;
        }
    });
    
    html += '</tbody></table>';
    
    contentDiv.innerHTML = html;
}

// 页面加载时加载默认数据
document.addEventListener('DOMContentLoaded', function() {
    loadSingleIndicator();
});


