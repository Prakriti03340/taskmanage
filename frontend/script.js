let userRole = null;
let chartInstance = null;
let nextTaskId = 5;

const DUMMY_USERS = {
    'manager': { password: 'admin123', role: 'MANAGER' },
    'employee': { password: 'user123', role: 'EMPLOYEE' }
};

let dummyTasks = [
    { id: '1', title: 'Design Landing Page Mockups', description: 'Create high-fidelity mockups...', deadline: '2025-10-05', priority: 'High', assignedTo: 'Team Member', status: 'Ongoing' },
    { id: '2', title: 'Review Q3 Budget Report', description: 'Check budget vs actuals...', deadline: '2025-09-28', priority: 'High', assignedTo: 'Team Member', status: 'Pending' },
    { id: '3', title: 'Implement Work Sync API Hook', description: 'Frontend task for D&D...', deadline: '2025-10-15', priority: 'Medium', assignedTo: 'Team Member', status: 'Completed' },
    { id: '4', title: 'Draft Quarterly Sync-Up Agenda', description: '', deadline: '2025-11-01', priority: 'Low', assignedTo: 'Team Member', status: 'Pending' }
];

// ---------- LOGIN & LOGOUT ----------
window.handleLogin = function(event) {
    event.preventDefault();
    const id = document.getElementById('loginId').value.trim().toLowerCase();
    const password = document.getElementById('loginPassword').value;

    const user = DUMMY_USERS[id];
    if (user && user.password === password) {
        userRole = user.role;
        setupRoleBasedUI();
        showAppContainer();
        renderKanbanBoard();
        alertBox(`Logged in as ${userRole}`, "success");
    } else {
        alertBox("Invalid ID or Password. Try again.", "danger");
    }
};

window.handleLogout = function () {
    userRole = null;
    document.getElementById('loginId').value = '';
    document.getElementById('loginPassword').value = '';
    showLoginScreen();
    alertBox("Logged out successfully.", "info");
};

function showAppContainer() {
    document.getElementById('loginScreen').classList.add('hidden');
    document.getElementById('appContainer').classList.remove('app-hidden');
}
function showLoginScreen() {
    document.getElementById('loginScreen').classList.remove('hidden');
    document.getElementById('appContainer').classList.add('app-hidden');
}

// ---------- UI ROLE SETUP ----------
function setupRoleBasedUI() {
    document.getElementById('userRoleDisplay').textContent = userRole;
    const banner = document.getElementById('user-info-banner');
    const newTaskButton = document.getElementById('newTaskButton');

    if (userRole === 'MANAGER') {
        newTaskButton.classList.remove('app-hidden');
        banner.className = 'mb-4 text-sm font-medium p-2 rounded-lg bg-red-100 text-red-700';
        banner.innerHTML = `<strong>MANAGER SYNC:</strong> You can assign, edit, and delete tasks.`;
    } else {
        newTaskButton.classList.add('app-hidden');
        banner.className = 'mb-4 text-sm font-medium p-2 rounded-lg bg-green-100 text-green-700';
        banner.innerHTML = `<strong>EMPLOYEE SYNC:</strong> You can only move tasks between columns.`;
    }
}

// ---------- TASK MODAL ----------
window.openTaskModal = function(taskId = null) {
    if (userRole !== 'MANAGER') return;

    const modal = document.getElementById('taskModal');
    const title = document.getElementById('modalTitle');
    const submitBtn = document.getElementById('modalSubmitButton');
    const deleteBtn = document.getElementById('deleteButton');
    const form = document.getElementById('taskForm');

    form.reset();

    if (taskId) {
        const task = dummyTasks.find(t => t.id === taskId);
        if (!task) return;

        title.textContent = "Edit Task: " + task.title;
        submitBtn.textContent = "Save Changes";
        deleteBtn.classList.remove('app-hidden');

        document.getElementById('taskId').value = task.id;
        document.getElementById('title').value = task.title;
        document.getElementById('description').value = task.description || '';
        document.getElementById('deadline').value = task.deadline;
        document.getElementById('priority').value = task.priority;
        document.getElementById('assignedTo').value = task.assignedTo || 'Team Member';
        document.getElementById('status').value = task.status;
    } else {
        title.textContent = "Assign New Task";
        submitBtn.textContent = "Create Task";
        deleteBtn.classList.add('app-hidden');
        document.getElementById('taskId').value = '';
        document.getElementById('status').value = 'Pending';
        document.getElementById('deadline').value = new Date().toISOString().split('T')[0];
    }

    modal.classList.remove('hidden');
    modal.classList.add('flex');
};

window.closeTaskModal = function() {
    const modal = document.getElementById('taskModal');
    modal.classList.add('hidden');
    modal.classList.remove('flex');
};

window.handleTaskSubmit = function(e) {
    e.preventDefault();
    if (userRole !== 'MANAGER') return;

    const taskId = document.getElementById('taskId').value;
    const taskData = {
        id: taskId || String(nextTaskId++),
        title: document.getElementById('title').value,
        description: document.getElementById('description').value,
        deadline: document.getElementById('deadline').value,
        priority: document.getElementById('priority').value,
        assignedTo: document.getElementById('assignedTo').value,
        status: document.getElementById('status').value
    };

    if (taskId) {
        const index = dummyTasks.findIndex(t => t.id === taskId);
        if (index !== -1) {
            dummyTasks[index] = taskData;
            alertBox("Task updated!", "success");
        }
    } else {
        dummyTasks.push(taskData);
        alertBox("Task created!", "success");
    }

    closeTaskModal();
    renderKanbanBoard();
};

window.handleTaskDelete = function () {
    const taskId = document.getElementById('taskId').value;
    const confirmed = prompt("Type DELETE to confirm task deletion.");
    if (confirmed === 'DELETE') {
        dummyTasks = dummyTasks.filter(t => t.id !== taskId);
        alertBox("Task deleted!", "danger");
        closeTaskModal();
        renderKanbanBoard();
    } else {
        alertBox("Deletion cancelled.", "info");
    }
};

// ---------- TASK RENDERING ----------
function renderKanbanBoard() {
    const statuses = ['Pending', 'Ongoing', 'Completed'];
    statuses.forEach(status => {
        const container = document.getElementById(`tasks-${status}`);
        container.innerHTML = '';

        dummyTasks
            .filter(t => t.status === status)
            .sort((a, b) => new Date(a.deadline) - new Date(b.deadline))
            .forEach(task => {
                const card = createTaskCard(task);
                container.appendChild(card);
            });
    });
    updateDashboard();
}

function createTaskCard(task) {
    const card = document.createElement('div');
    card.className = 'task-card bg-white p-4 rounded-xl shadow cursor-pointer border border-gray-200 hover:shadow-md transition';
    card.setAttribute('draggable', true);
    card.setAttribute('ondragstart', 'drag(event)');
    card.dataset.taskId = task.id;
    card.id = `task-${task.id}`;

    if (userRole === 'MANAGER') {
        card.setAttribute('onclick', `openTaskModal('${task.id}')`);
    } else {
        card.setAttribute('onclick', `alertBox('Editing disabled in Employee View', 'info')`);
    }

    const isLate = task.deadline < new Date().toISOString().split('T')[0] && task.status !== 'Completed';
    const deadlineClass = isLate ? 'text-red-500 font-semibold' : 'text-gray-600';

    card.innerHTML = `
        <div class="mb-2 font-bold text-gray-800">${task.title}</div>
        <div class="text-sm text-gray-500 mb-1">Assigned to: ${task.assignedTo}</div>
        <div class="text-sm mb-2"><span class="font-medium">Priority:</span> ${task.priority}</div>
        <div class="text-sm ${deadlineClass}">Deadline: ${task.deadline} ${isLate ? '(Late)' : ''}</div>
    `;
    return card;
}

// ---------- DASHBOARD ----------
function updateDashboard() {
    const total = dummyTasks.length;
    const ongoing = dummyTasks.filter(t => t.status === 'Ongoing').length;
    const completed = dummyTasks.filter(t => t.status === 'Completed').length;
    const pending = dummyTasks.filter(t => t.status === 'Pending').length;

    document.getElementById('total-tasks').textContent = total;
    document.getElementById('ongoing-tasks').textContent = ongoing;
    document.getElementById('completed-rate').textContent = total > 0 ? `${Math.round((completed / total) * 100)}%` : '0%';

    renderChart(pending, ongoing, completed);
}

// ---------- CHART ----------
function renderChart(pending, ongoing, completed) {
    const ctx = document.getElementById('taskStatusChart').getContext('2d');
    if (chartInstance) chartInstance.destroy();

    chartInstance = new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: ['Pending', 'Ongoing', 'Completed'],
            datasets: [{
                data: [pending, ongoing, completed],
                backgroundColor: ['#f87171', '#fbbf24', '#34d399']
            }]
        },
        options: {
            plugins: {
                legend: { position: 'bottom' },
                title: { display: true, text: 'Task Status Overview' }
            }
        }
    });
}

// ---------- DRAG & DROP ----------
window.drag = function (ev) {
    ev.dataTransfer.setData("text", ev.target.dataset.taskId);
};

window.allowDrop = function (ev) {
    ev.preventDefault();
};

window.drop = function (ev, newStatus) {
    ev.preventDefault();
    const taskId = ev.dataTransfer.getData("text");
    const task = dummyTasks.find(t => t.id === taskId);
    if (task && task.status !== newStatus) {
        task.status = newStatus;
        renderKanbanBoard();
        alertBox(`Task moved to ${newStatus}`, "success");
    }
};

// ---------- ALERT BOX ----------
function alertBox(message, type = "info") {
    const container = document.createElement("div");
    container.className = `fixed top-4 right-4 z-50 p-4 rounded shadow text-white font-semibold transition-opacity duration-300
        ${type === 'success' ? 'bg-green-500' :
           type === 'danger' ? 'bg-red-500' :
           type === 'info' ? 'bg-blue-500' : 'bg-gray-600'}`;
    container.textContent = message;
    document.body.appendChild(container);
    setTimeout(() => {
        container.style.opacity = 0;
        setTimeout(() => container.remove(), 300);
    }, 3000);
}

// ---------- INIT ----------
window.onload = function () {
    showLoginScreen();
};
