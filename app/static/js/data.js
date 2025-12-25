let currentPage = 1;
const perPage = 20;

// 页面加载时加载数据
document.addEventListener('DOMContentLoaded', function() {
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

// 加载数据列表
function loadData(page = 1) {
    currentPage = page;
    fetch(`/data/list?page=${page}&per_page=${perPage}`)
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
        tbody.innerHTML = '<tr><td colspan="8" style="text-align: center;">暂无数据</td></tr>';
        return;
    }
    
    data.forEach(item => {
        const tr = document.createElement('tr');
        tr.innerHTML = `
            <td>${item.date || '-'}</td>
            <td>${item.physical_activity !== null ? item.physical_activity.toFixed(2) : '-'}</td>
            <td>${item.steps || '-'}</td>
            <td>${item.nutrition_score !== null ? item.nutrition_score.toFixed(1) : '-'}</td>
            <td>${item.sleep_duration !== null ? item.sleep_duration.toFixed(2) : '-'}</td>
            <td>${item.stress_level !== null ? item.stress_level.toFixed(1) : '-'}</td>
            <td>${item.health_status || '-'}</td>
            <td>
                <button onclick="editData(${item.id})" class="btn btn-secondary" style="padding: 5px 10px; margin-right: 5px;">编辑</button>
                <button onclick="deleteData(${item.id})" class="btn btn-secondary" style="padding: 5px 10px; background-color: #e74c3c;">删除</button>
            </td>
        `;
        tbody.appendChild(tr);
    });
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
    
    const formData = new FormData();
    formData.append('file', file);
    
    const messageDiv = document.getElementById('upload-message');
    messageDiv.innerHTML = '<p>正在上传...</p>';
    
    fetch('/data/upload', {
        method: 'POST',
        body: formData
    })
    .then(response => response.json())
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
        messageDiv.innerHTML = `<p style="color: red;">上传失败: ${error}</p>`;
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

// 添加数据
function addData() {
    const data = {
        date: document.getElementById('add-date').value,
        physical_activity: document.getElementById('add-activity').value || null,
        steps: document.getElementById('add-steps').value || null,
        nutrition_score: document.getElementById('add-nutrition').value || null,
        calories: document.getElementById('add-calories').value || null,
        sleep_duration: document.getElementById('add-sleep-duration').value || null,
        sleep_quality: document.getElementById('add-sleep-quality').value || null,
        stress_level: document.getElementById('add-stress').value || null,
        heart_rate: document.getElementById('add-heart-rate').value || null,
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
            loadData(currentPage);
        } else {
            alert('删除失败: ' + data.message);
        }
    })
    .catch(error => {
        alert('删除失败: ' + error);
    });
}

// 点击模态框外部关闭
window.onclick = function(event) {
    const modal = document.getElementById('add-form-modal');
    if (event.target === modal) {
        closeModal();
    }
}
