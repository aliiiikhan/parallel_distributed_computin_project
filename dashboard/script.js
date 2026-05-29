/**
 * Distributed Task Scheduler - Frontend JavaScript
 * Handles real-time updates and user interactions
 */

// Configuration
const API_BASE = '';
const REFRESH_INTERVAL = 2000; // 2 seconds

// DOM Elements
const elements = {
    totalTasks: document.getElementById('total-tasks'),
    pendingTasks: document.getElementById('pending-tasks'),
    runningTasks: document.getElementById('running-tasks'),
    completedTasks: document.getElementById('completed-tasks'),
    activeWorkers: document.getElementById('active-workers'),
    tasksList: document.getElementById('tasks-list'),
    workersList: document.getElementById('workers-list'),
    addTaskForm: document.getElementById('add-task-form'),
    priorityInput: document.getElementById('task-priority'),
    priorityValue: document.getElementById('priority-value'),
    complexityInput: document.getElementById('task-complexity'),
    complexityValue: document.getElementById('complexity-value'),
    toast: document.getElementById('toast'),
    toastMessage: document.getElementById('toast-message')
};

// Initialize
document.addEventListener('DOMContentLoaded', () => {
    initEventListeners();
    startAutoRefresh();
    updateStatus();
    updateTasks();
    updateWorkers();
});

// Event Listeners
function initEventListeners() {
    // Priority slider
    elements.priorityInput.addEventListener('input', (e) => {
        elements.priorityValue.textContent = e.target.value;
    });
    
    // Complexity slider
    elements.complexityInput.addEventListener('input', (e) => {
        elements.complexityValue.textContent = e.target.value;
    });
    
    // Add task form
    elements.addTaskForm.addEventListener('submit', async (e) => {
        e.preventDefault();
        await addTask();
    });
}

// API Functions
async function fetchAPI(endpoint, options = {}) {
    try {
        const response = await fetch(`${API_BASE}${endpoint}`, options);
        if (!response.ok) throw new Error('API Error');
        return await response.json();
    } catch (error) {
        console.error('API Error:', error);
        return null;
    }
}

// Update System Status
async function updateStatus() {
    const data = await fetchAPI('/api/status');
    if (!data) return;
    
    animateNumber(elements.totalTasks, data.total_tasks);
    animateNumber(elements.pendingTasks, data.pending);
    animateNumber(elements.runningTasks, data.running);
    animateNumber(elements.completedTasks, data.completed);
    animateNumber(elements.activeWorkers, data.active_workers);
}

// Update Tasks List
async function updateTasks() {
    const tasks = await fetchAPI('/api/tasks');
    if (!tasks) return;
    
    if (tasks.length === 0) {
        elements.tasksList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-inbox"></i>
                <p>No tasks yet. Add a task to get started!</p>
            </div>
        `;
        return;
    }
    
    // Sort by created time (newest first)
    tasks.sort((a, b) => b.id.localeCompare(a.id));
    
    elements.tasksList.innerHTML = tasks.map(task => createTaskHTML(task)).join('');
}

// Update Workers List
async function updateWorkers() {
    const workers = await fetchAPI('/api/workers');
    if (!workers || workers.length === 0) {
        elements.workersList.innerHTML = `
            <div class="empty-state">
                <i class="fas fa-server"></i>
                <p>No workers registered yet.</p>
            </div>
        `;
        return;
    }
    
    elements.workersList.innerHTML = workers.map(worker => createWorkerHTML(worker)).join('');
}

// Create Task HTML
function createTaskHTML(task) {
    const statusClass = `status-${task.status.toLowerCase()}`;
    const progressClass = task.status === 'COMPLETED' ? 'completed' : '';
    
    let workerInfo = '';
    if (task.assigned_worker) {
        workerInfo = `<div class="task-worker"><i class="fas fa-server"></i> Worker: ${task.assigned_worker}</div>`;
    }
    
    let resultInfo = '';
    if (task.result) {
        resultInfo = `<div class="task-result"><i class="fas fa-check"></i> ${task.result}</div>`;
    }
    
    return `
        <div class="task-item" data-task-id="${task.id}">
            <div class="task-header">
                <span class="task-id">${task.id}</span>
                <span class="task-status ${statusClass}">${task.status}</span>
            </div>
            <div class="task-name">${task.name}</div>
            <div class="task-meta">
                <span><i class="fas fa-flag"></i> Priority: ${task.priority}</span>
                <span><i class="fas fa-cogs"></i> Complexity: ${task.complexity}</span>
                <span><i class="fas fa-clock"></i> ${task.created_at}</span>
            </div>
            <div class="progress-container">
                <div class="progress-bar ${progressClass}" style="width: ${task.progress}%"></div>
            </div>
            ${workerInfo}
            ${resultInfo}
        </div>
    `;
}

// Create Worker HTML
function createWorkerHTML(worker) {
    const statusDotClass = worker.status.toLowerCase() === 'idle' ? 'idle' : 'busy';
    const currentTask = worker.current_task ? `<div>Processing: ${worker.current_task}</div>` : '';
    
    return `
        <div class="worker-item">
            <div class="worker-avatar">
                <i class="fas fa-robot"></i>
            </div>
            <div class="worker-info">
                <div class="worker-name">${worker.id}</div>
                <div class="worker-status">
                    <span class="status-dot ${statusDotClass}"></span>
                    ${worker.status}
                </div>
                ${currentTask}
            </div>
            <div class="worker-tasks">
                <i class="fas fa-check-circle"></i> ${worker.tasks_completed} done
            </div>
        </div>
    `;
}

// Add New Task
async function addTask() {
    const name = document.getElementById('task-name').value;
    const priority = elements.priorityInput.value;
    const complexity = elements.complexityInput.value;
    
    const formData = new URLSearchParams();
    formData.append('name', name);
    formData.append('priority', priority);
    formData.append('complexity', complexity);
    
    const result = await fetchAPI('/api/add-task', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
        },
        body: formData
    });
    
    if (result && result.success) {
        showToast(`Task ${result.task_id} added successfully!`);
        document.getElementById('task-name').value = '';
        updateTasks();
        updateStatus();
    }
}

// Show Toast Notification
function showToast(message) {
    elements.toastMessage.textContent = message;
    elements.toast.classList.add('show');
    
    setTimeout(() => {
        elements.toast.classList.remove('show');
    }, 3000);
}

// Animate Number Counter
function animateNumber(element, target) {
    const current = parseInt(element.textContent) || 0;
    if (current === target) return;
    
    const diff = target - current;
    const step = diff > 0 ? 1 : -1;
    const duration = 500;
    const interval = duration / Math.abs(diff);
    
    let currentNum = current;
    const timer = setInterval(() => {
        currentNum += step;
        element.textContent = currentNum;
        
        if (currentNum === target) {
            clearInterval(timer);
        }
    }, Math.max(interval, 10));
}

// Auto Refresh
function startAutoRefresh() {
    setInterval(() => {
        updateStatus();
        updateTasks();
        updateWorkers();
    }, REFRESH_INTERVAL);
}

// Register a simulated worker (for demo)
async function registerWorker(workerId) {
    const formData = new URLSearchParams();
    formData.append('worker_id', workerId);
    
    await fetchAPI('/api/register-worker', {
        method: 'POST',
        headers: {
            'Content-Type': 'application/x-www-form-urlencoded'
        },
        body: formData
    });
}

// Auto-register workers on load
setTimeout(() => {
    ['Worker-Alpha', 'Worker-Beta', 'Worker-Gamma'].forEach((worker, index) => {
        setTimeout(() => registerWorker(worker), index * 1000);
    });
}, 1000);