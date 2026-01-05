let currentPage = 1;
const perPage = 20;
let selectedIds = new Set(); // 存储选中的记录ID
let selectedUserId = null; // 当前选中的用户ID（用于筛选）
let usersList = []; // 用户列表

// 格式化健康状态，添加颜色
function formatHealthStatus(status) {
    if (!status) return '-';
    
    const statusMap = {
        'Good': { text: '良好', class: 'health-status-good' },
        'Average': { text: '一般', class: 'health-status-average' },
        'Poor': { text: '较差', class: 'health-status-poor' },
        '良好': { text: '良好', class: 'health-status-good' },
        '一般': { text: '一般', class: 'health-status-average' },
        '较差': { text: '较差', class: 'health-status-poor' }
    };
    
    const statusInfo = statusMap[status] || { text: status, class: '' };
    return `<span class="${statusInfo.class}">${statusInfo.text}</span>`;
}

// 获取评分颜色
function getScoreColor(score) {
    if (score >= 80) return '#2ecc71';
    if (score >= 60) return '#3498db';
    if (score >= 40) return '#f39c12';
    return '#e74c3c';
}

// 页面加载时加载数据
document.addEventListener('DOMContentLoaded', function() {
    loadUsers(); // 先加载用户列表
    loadData();
    
    // 文件上传处理
    document.getElementById('upload-form').addEventListener('submit', function(e) {
        e.preventDefault();
        uploadFile();
    });
    
    // 添加数据表单处理
    document.getElementById('add-data-form').addEventListener('submit', function(e) {
        e.preventDefault();
        addData();
    });
});

// 加载用户列表
function loadUsers() {
    fetch('/data/users')
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                usersList = data.users;
                populateUserSelects();
            } else {
                console.error('加载用户列表失败:', data.message);
            }
        })
        .catch(error => {
            console.error('加载用户列表失败:', error);
        });
}

// 填充用户选择下拉框
function populateUserSelects() {
    const userFilter = document.getElementById('user-filter');
    const uploadUserSelect = document.getElementById('upload-user-select');
    const addUserId = document.getElementById('add-user-id');
    
    // 清空现有选项（保留第一个选项）
    if (userFilter) {
        userFilter.innerHTML = '<option value="">全部用户</option>';
        usersList.forEach(user => {
            const option = document.createElement('option');
            option.value = user.id;
            option.textContent = `${user.username} (${user.email})`;
            userFilter.appendChild(option);
        });
    }
    
    if (uploadUserSelect) {
        uploadUserSelect.innerHTML = '<option value="">当前用户（管理员）</option>';
        usersList.forEach(user => {
            const option = document.createElement('option');
            option.value = user.id;
            option.textContent = `${user.username} (${user.email})`;
            uploadUserSelect.appendChild(option);
        });
    }
    
    if (addUserId) {
        addUserId.innerHTML = '<option value="">请选择用户</option>';
        usersList.forEach(user => {
            const option = document.createElement('option');
            option.value = user.id;
            option.textContent = `${user.username} (${user.email})`;
            addUserId.appendChild(option);
        });
    }
}

// 按用户筛选
function filterByUser() {
    const userFilter = document.getElementById('user-filter');
    selectedUserId = userFilter.value ? parseInt(userFilter.value) : null;
    currentPage = 1; // 重置到第一页
    loadData();
}

// 清除用户筛选
function clearUserFilter() {
    const userFilter = document.getElementById('user-filter');
    userFilter.value = '';
    selectedUserId = null;
    currentPage = 1;
    loadData();
}

// 加载数据列表
function loadData(page = 1) {
    currentPage = page;
    let url = `/data/list?page=${page}&per_page=${perPage}`;
    if (selectedUserId) {
        url += `&user_id=${selectedUserId}`;
    }
    
    fetch(url)
        .then(response => response.json())
        .then(data => {
            if (data.success) {
                renderTable(data.data);
                renderPagination(data.total, data.pages, page);
            }
        })
        .catch(error => {
            console.error('加载数据失败:', error);
        });
}

// 渲染表格
function renderTable(data) {
    const tbody = document.getElementById('data-tbody');
    tbody.innerHTML = '';
    
    if (data.length === 0) {
        tbody.innerHTML = '<tr><td colspan="16" style="text-align: center;">暂无数据</td></tr>';
        return;
    }
    
    // 清空当前页的选择状态（保留其他页面的选择）
    const currentPageIds = data.map(item => item.id);
    selectedIds.forEach(id => {
        if (!currentPageIds.includes(id)) {
            // 移除不在当前页的选中项（因为它们已经不在当前页了）
        }
    });
    
    data.forEach(item => {
        const tr = document.createElement('tr');
        const isChecked = selectedIds.has(item.id);
        tr.innerHTML = `
            <td style="text-align: center;">
                <input type="checkbox" class="row-checkbox" value="${item.id}" 
                       ${isChecked ? 'checked' : ''} 
                       onchange="updateSelection()"
                       style="cursor: pointer;">
            </td>
            <td style="font-weight: 500; color: #3498db;">${item.username || `用户#${item.user_id}`}</td>
            <td>${item.date || '-'}</td>
            <td>${item.physical_activity !== null && item.physical_activity !== undefined ? Math.round(item.physical_activity) + ' 分钟' : '-'}</td>
            <td>${item.nutrition_score !== null && item.nutrition_score !== undefined ? (item.nutrition_score / 10).toFixed(1) + ' 分' : '-'}</td>
            <td>${item.sleep_duration !== null && item.sleep_duration !== undefined ? item.sleep_duration.toFixed(1) + ' 小时' : '-'}</td>
            <td>${item.stress_level !== null && item.stress_level !== undefined ? ((item.stress_level / 100 * 9) + 1).toFixed(1) + ' 分' : '-'}</td>
            <td>${item.mindfulness !== null && item.mindfulness !== undefined ? Math.round(item.mindfulness * 0.6) + ' 分钟' : '-'}</td>
            <td>${item.water_intake !== null && item.water_intake !== undefined ? item.water_intake.toFixed(1) + ' 升' : '-'}</td>
            <td>${item.bmi !== null && item.bmi !== undefined ? item.bmi.toFixed(1) : '-'}</td>
            <td>${item.alcohol !== null && item.alcohol !== undefined ? (item.alcohol * 7).toFixed(1) + ' 单位/周' : '-'}</td>
            <td>${item.smoking !== null && item.smoking !== undefined ? (item.smoking > 0 ? item.smoking + ' 支' : '无') : '-'}</td>
            <td>${item.overall_health_score !== null && item.overall_health_score !== undefined ? item.overall_health_score.toFixed(1) : '-'}</td>
            <td>
                ${item.overall_health_score !== null && item.overall_health_score !== undefined ? 
                    `<span style="font-weight: 600; color: ${getScoreColor(item.overall_health_score)};">${item.overall_health_score.toFixed(1)}</span>` : 
                    '<span style="color: #999; font-style: italic;">未计算</span>'
                }
            </td>
            <td>${formatHealthStatus(item.health_status)}</td>
            <td>
                <button onclick="editData(${item.id})" class="btn btn-secondary" style="padding: 5px 10px; margin-right: 5px;">编辑</button>
                <button onclick="deleteData(${item.id})" class="btn btn-secondary" style="padding: 5px 10px; background-color: #e74c3c;">删除</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
    
    // 更新全选复选框状态
    updateSelectAllCheckbox();
    // 更新批量删除按钮状态
    updateBatchDeleteButton();
    // 更新清除按钮状态
    updateClearButton();
}

// 渲染分页
function renderPagination(total, pages, current) {
    const pagination = document.getElementById('pagination');
    pagination.innerHTML = '';
    
    if (pages <= 1) return;
    
    // 上一页
    if (current > 1) {
        const prevBtn = document.createElement('button');
        prevBtn.textContent = '上一页';
        prevBtn.onclick = () => loadData(current - 1);
        pagination.appendChild(prevBtn);
    }
    
    // 页码
    for (let i = 1; i <= pages; i++) {
        if (i === 1 || i === pages || (i >= current - 2 && i <= current + 2)) {
            const pageBtn = document.createElement('button');
            pageBtn.textContent = i;
            pageBtn.className = i === current ? 'active' : '';
            pageBtn.onclick = () => loadData(i);
            pagination.appendChild(pageBtn);
        } else if (i === current - 3 || i === current + 3) {
            const ellipsis = document.createElement('span');
            ellipsis.textContent = '...';
            ellipsis.style.padding = '8px';
            pagination.appendChild(ellipsis);
        }
    }
    
    // 下一页
    if (current < pages) {
        const nextBtn = document.createElement('button');
        nextBtn.textContent = '下一页';
        nextBtn.onclick = () => loadData(current + 1);
        pagination.appendChild(nextBtn);
    }
}

// 上传文件
function uploadFile() {
    const fileInput = document.getElementById('file-input');
    const file = fileInput.files[0];
    
    if (!file) {
        alert('请选择文件');
        return;
    }
    
    const uploadUserSelect = document.getElementById('upload-user-select');
    const targetUserId = uploadUserSelect ? uploadUserSelect.value : '';
    
    const formData = new FormData();
    formData.append('file', file);
    if (targetUserId) {
        formData.append('user_id', targetUserId);
    }
    
    const messageDiv = document.getElementById('upload-message');
    messageDiv.innerHTML = '<p>正在上传...</p>';
    
    fetch('/data/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => {
        // 检查响应类型
        const contentType = response.headers.get('content-type');
        if (contentType && contentType.includes('application/json')) {
            return response.json();
        } else {
            // 如果不是JSON，读取文本内容
            return response.text().then(text => {
                throw new Error('服务器返回了非JSON响应: ' + text.substring(0, 100));
            });
        }
    })
    .then(data => {
        if (data.success) {
            messageDiv.innerHTML = `<p style="color: green;">${data.message}</p>`;
            fileInput.value = '';
            loadData(currentPage); // 重新加载数据
        } else {
            messageDiv.innerHTML = `<p style="color: red;">${data.message}</p>`;
        }
    })
    .catch(error => {
        console.error('Upload error:', error);
        messageDiv.innerHTML = `<p style="color: red;">上传失败: ${error.message}</p>`;
    });
}

// 显示添加表单
function showAddForm() {
    document.getElementById('add-form-modal').style.display = 'block';
    // 设置默认日期为今天
    document.getElementById('add-date').value = new Date().toISOString().split('T')[0];
}

// 关闭模态框
function closeModal() {
    document.getElementById('add-form-modal').style.display = 'none';
    document.getElementById('add-data-form').reset();
}

// 辅助函数：安全转换为数值
function safeParseNumber(value, isInt = false) {
    if (!value || value === '' || value === null || value === undefined) {
        return null;
    }
    const num = isInt ? parseInt(value, 10) : parseFloat(value);
    return isNaN(num) ? null : num;
}

// 添加数据
function addData() {
    const addUserId = document.getElementById('add-user-id');
    const userId = addUserId ? addUserId.value : null;
    
    if (!userId) {
        alert('请选择目标用户');
        return;
    }
    
    const data = {
        user_id: parseInt(userId),
        date: document.getElementById('add-date').value,
        // 运动指标
        physical_activity: safeParseNumber(document.getElementById('add-activity').value),
        aerobic_exercise: safeParseNumber(document.getElementById('add-aerobic-exercise').value),
        strength_training: safeParseNumber(document.getElementById('add-strength-training').value),
        // 营养指标 - 总体
        nutrition_score: safeParseNumber(document.getElementById('add-nutrition').value),
        calories: safeParseNumber(document.getElementById('add-calories').value),
        // 营养指标 - 细分
        protein: safeParseNumber(document.getElementById('add-protein').value),
        glucose: safeParseNumber(document.getElementById('add-glucose').value),
        vitamins: safeParseNumber(document.getElementById('add-vitamins').value),
        dietary_fiber: safeParseNumber(document.getElementById('add-dietary-fiber').value),
        // 睡眠指标
        sleep_duration: safeParseNumber(document.getElementById('add-sleep-duration').value),
        sleep_quality: safeParseNumber(document.getElementById('add-sleep-quality').value),
        // 其他健康指标
        stress_level: safeParseNumber(document.getElementById('add-stress').value),
        heart_rate: safeParseNumber(document.getElementById('add-heart-rate').value, true), // 整数类型
        mindfulness: safeParseNumber(document.getElementById('add-mindfulness').value),
        water_intake: safeParseNumber(document.getElementById('add-water-intake').value),
        bmi: safeParseNumber(document.getElementById('add-bmi').value),
        alcohol: safeParseNumber(document.getElementById('add-alcohol').value),
        smoking: safeParseNumber(document.getElementById('add-smoking').value, true), // 整数类型
        // 健康评分和状态
        overall_health_score: safeParseNumber(document.getElementById('add-overall-health-score').value),
        health_status: document.getElementById('add-status').value || null
    };
    
    // 如果没有选择健康状态，使用智能评估
    if (!data.health_status) {
        fetch('/analysis/assess', {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify(data)
        })
        .then(response => response.json())
        .then(result => {
            if (result.success) {
                data.health_status = result.predicted_status;
                submitData(data);
            } else {
                submitData(data);
            }
        })
        .catch(() => {
            submitData(data);
        });
    } else {
        submitData(data);
    }
}

// 提交数据
function submitData(data) {
    fetch('/data/add', {
        method: 'POST',
        headers: {'Content-Type': 'application/json'},
        body: JSON.stringify(data)
    })
    .then(response => response.json())
    .then(result => {
        if (result.success) {
            alert('添加成功');
            closeModal();
            loadData(currentPage);
        } else {
            alert('添加失败: ' + result.message);
        }
    })
    .catch(error => {
        alert('添加失败: ' + error);
    });
}

// 编辑数据
function editData(id) {
    // 这里可以实现编辑功能
    alert('编辑功能开发中...');
}

// 删除数据
function deleteData(id) {
    if (!confirm('确定要删除这条记录吗？')) {
        return;
    }
    
    fetch(`/data/delete/${id}`, {
        method: 'DELETE'
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert('删除成功');
            // 如果该记录被选中，从选中列表中移除
            selectedIds.delete(id);
            loadData(currentPage);
        } else {
            alert('删除失败: ' + data.message);
        }
    })
    .catch(error => {
        alert('删除失败: ' + error);
    });
}

// 全选/取消全选（由复选框触发）
function toggleSelectAll() {
    const selectAllCheckbox = document.getElementById('select-all-checkbox');
    if (!selectAllCheckbox) return;
    
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    const isChecked = selectAllCheckbox.checked;
    
    // 更新所有行的复选框
    rowCheckboxes.forEach(checkbox => {
        checkbox.checked = isChecked;
        const id = parseInt(checkbox.value);
        if (isChecked) {
            selectedIds.add(id);
        } else {
            selectedIds.delete(id);
        }
    });
    
    updateBatchDeleteButton();
    updateClearButton();
}

// 全选当前页
function selectAllCurrentPage() {
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    const selectAllCheckbox = document.getElementById('select-all-checkbox');
    
    if (rowCheckboxes.length === 0) {
        alert('当前页没有数据');
        return;
    }
    
    // 选中当前页所有记录
    rowCheckboxes.forEach(checkbox => {
        checkbox.checked = true;
        const id = parseInt(checkbox.value);
        selectedIds.add(id);
    });
    
    // 更新全选复选框状态
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = true;
        selectAllCheckbox.indeterminate = false;
    }
    
    updateBatchDeleteButton();
    updateClearButton();
}

// 清除所有选择
function clearAllSelection() {
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    const selectAllCheckbox = document.getElementById('select-all-checkbox');
    
    // 清除所有选中
    rowCheckboxes.forEach(checkbox => {
        checkbox.checked = false;
    });
    
    selectedIds.clear();
    
    // 更新全选复选框状态
    if (selectAllCheckbox) {
        selectAllCheckbox.checked = false;
        selectAllCheckbox.indeterminate = false;
    }
    
    updateBatchDeleteButton();
    updateClearButton();
}

// 更新清除选择按钮状态
function updateClearButton() {
    const clearBtn = document.getElementById('clear-all-btn');
    if (clearBtn) {
        if (selectedIds.size > 0) {
            clearBtn.style.display = 'inline-block';
        } else {
            clearBtn.style.display = 'none';
        }
    }
}

// 更新全选复选框状态
function updateSelectAllCheckbox() {
    const selectAllCheckbox = document.getElementById('select-all-checkbox');
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    
    if (rowCheckboxes.length === 0) {
        selectAllCheckbox.checked = false;
        selectAllCheckbox.indeterminate = false;
        return;
    }
    
    const checkedCount = Array.from(rowCheckboxes).filter(cb => cb.checked).length;
    
    if (checkedCount === 0) {
        selectAllCheckbox.checked = false;
        selectAllCheckbox.indeterminate = false;
    } else if (checkedCount === rowCheckboxes.length) {
        selectAllCheckbox.checked = true;
        selectAllCheckbox.indeterminate = false;
    } else {
        selectAllCheckbox.checked = false;
        selectAllCheckbox.indeterminate = true;
    }
}

// 更新选择状态
function updateSelection() {
    const rowCheckboxes = document.querySelectorAll('.row-checkbox');
    
    selectedIds.clear();
    rowCheckboxes.forEach(checkbox => {
        if (checkbox.checked) {
            selectedIds.add(parseInt(checkbox.value));
        }
    });
    
    updateSelectAllCheckbox();
    updateBatchDeleteButton();
    updateClearButton();
}

// 更新批量删除按钮状态
function updateBatchDeleteButton() {
    const batchDeleteBtn = document.getElementById('batch-delete-btn');
    const selectedCountSpan = document.getElementById('selected-count');
    const hint = document.getElementById('batch-operation-hint');
    
    const count = selectedIds.size;
    selectedCountSpan.textContent = count;
    
    if (count > 0) {
        batchDeleteBtn.style.display = 'inline-block';
        batchDeleteBtn.disabled = false;
        hint.textContent = `已选择 ${count} 条记录`;
        hint.style.color = '#856404';
    } else {
        batchDeleteBtn.style.display = 'none';
        batchDeleteBtn.disabled = true;
        hint.textContent = '请选择要删除的记录';
        hint.style.color = '#856404';
    }
}

// 全选所有数据（跨页）
function selectAllData() {
    // 显示加载提示
    const btn = document.getElementById('select-all-data-btn');
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = '加载中...';
    
    fetch('/data/get_all_ids')
        .then(response => response.json())
        .then(data => {
            btn.disabled = false;
            btn.textContent = originalText;
            
            if (data.success) {
                // 将获取到的所有ID添加到selectedIds集合中
                data.ids.forEach(id => {
                    selectedIds.add(id);
                });
                
                // 更新当前页的复选框状态
                const rowCheckboxes = document.querySelectorAll('.row-checkbox');
                rowCheckboxes.forEach(checkbox => {
                    const id = parseInt(checkbox.value);
                    if (selectedIds.has(id)) {
                        checkbox.checked = true;
                    }
                });
                
                // 更新全选复选框状态（如果当前页全部选中则勾选，否则显示中间状态）
                updateSelectAllCheckbox();
                updateBatchDeleteButton();
                updateClearButton();
                
                alert(`已选择全部 ${data.total} 条记录`);
            } else {
                alert('获取数据失败: ' + data.message);
            }
        })
        .catch(error => {
            btn.disabled = false;
            btn.textContent = originalText;
            console.error('获取所有数据ID失败:', error);
            alert('获取数据失败: ' + error);
        });
}

// 批量删除
function batchDelete() {
    const ids = Array.from(selectedIds);
    
    if (ids.length === 0) {
        alert('请先选择要删除的记录');
        return;
    }
    
    if (!confirm(`确定要删除选中的 ${ids.length} 条记录吗？此操作不可恢复！`)) {
        return;
    }
    
    fetch('/data/batch_delete', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        },
        body: JSON.stringify({ ids: ids })
    })
    .then(response => response.json())
    .then(data => {
        if (data.success) {
            alert(`成功删除 ${data.deleted_count} 条记录`);
            selectedIds.clear();
            updateClearButton();
            loadData(currentPage); // 重新加载当前页数据
        } else {
            alert('批量删除失败: ' + data.message);
        }
    })
    .catch(error => {
        console.error('批量删除失败:', error);
        alert('批量删除失败: ' + error);
    });
}

// 删除全部数据
function deleteAllData() {
    // 三重确认，防止误操作
    const firstConfirm = confirm('警告：您即将删除所有数据！此操作不可恢复！\n\n确定要继续吗？');
    if (!firstConfirm) {
        return;
    }
    
    const secondConfirm = confirm('再次确认：这将删除您账户下的所有健康数据记录！\n\n您确定要继续吗？');
    if (!secondConfirm) {
        return;
    }
    
    const finalConfirm = confirm('最后确认：删除后将无法恢复！\n\n请输入"删除"确认操作（点击确定继续）');
    if (!finalConfirm) {
        return;
    }
    
    // 显示加载提示
    const btn = document.getElementById('delete-all-btn');
    const originalText = btn.textContent;
    btn.disabled = true;
    btn.textContent = '删除中...';
    
    fetch('/data/delete_all', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json'
        }
    })
    .then(response => response.json())
    .then(data => {
        btn.disabled = false;
        btn.textContent = originalText;
        
        if (data.success) {
            alert(`成功删除全部 ${data.deleted_count} 条记录`);
            selectedIds.clear();
            updateClearButton();
            loadData(1); // 重新加载第一页数据
        } else {
            alert('删除失败: ' + data.message);
        }
    })
    .catch(error => {
        btn.disabled = false;
        btn.textContent = originalText;
        console.error('删除全部数据失败:', error);
        alert('删除失败: ' + error);
    });
}

// 导入综合评分
async function importComprehensiveScore() {
    const startDate = document.getElementById('score-start-date').value;
    const endDate = document.getElementById('score-end-date').value;
    const overwrite = document.getElementById('score-overwrite').checked;
    const messageDiv = document.getElementById('score-import-message');
    
    if (!startDate || !endDate) {
        messageDiv.innerHTML = '<span style="color: red;">请选择开始日期和结束日期</span>';
        return;
    }
    
    if (new Date(startDate) > new Date(endDate)) {
        messageDiv.innerHTML = '<span style="color: red;">开始日期不能晚于结束日期</span>';
        return;
    }
    
    // 获取选中的用户ID
    const userFilter = document.getElementById('user-filter');
    const userId = userFilter.value ? parseInt(userFilter.value) : null;
    
    messageDiv.innerHTML = '<span style="color: #3498db;">正在计算并导入综合评分，请稍候...</span>';
    
    try {
        const response = await fetch('/data/import_comprehensive_score', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
            },
            body: JSON.stringify({
                user_id: userId,
                start_date: startDate,
                end_date: endDate,
                overwrite: overwrite
            })
        });
        
        const result = await response.json();
        
        if (result.success) {
            messageDiv.innerHTML = `<span style="color: green;">✅ 成功导入 ${result.count} 条记录的综合评分</span>`;
            // 重新加载数据
            setTimeout(() => {
                loadData(currentPage);
            }, 500);
        } else {
            messageDiv.innerHTML = `<span style="color: red;">导入失败: ${result.message}</span>`;
        }
    } catch (error) {
        messageDiv.innerHTML = `<span style="color: red;">导入出错: ${error.message}</span>`;
        console.error('导入综合评分出错:', error);
    }
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const modal = document.getElementById('add-form-modal');
    if (event.target === modal) {
        closeModal();
    }
}
