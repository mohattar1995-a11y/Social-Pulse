// Global JavaScript functions for the Crypto News Analyzer

// System status management
function updateSystemStatus() {
    fetch('/api/stats')
        .then(response => response.json())
        .then(data => {
            const statusElement = document.getElementById('system-status');
            if (statusElement) {
                const isOnline = data.system_status && data.system_status.analyzer_running;
                statusElement.className = `badge bg-${isOnline ? 'success' : 'danger'}`;
                statusElement.innerHTML = `<i class="bi bi-${isOnline ? 'check-circle' : 'x-circle'}"></i> ${isOnline ? 'يعمل' : 'متوقف'}`;
            }
        })
        .catch(error => {
            console.error('Error updating system status:', error);
            const statusElement = document.getElementById('system-status');
            if (statusElement) {
                statusElement.className = 'badge bg-warning';
                statusElement.innerHTML = '<i class="bi bi-exclamation-triangle"></i> خطأ';
            }
        });
}

// Notification functions
function showNotification(message, type = 'info') {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

// Loading state management
function showLoading(elementId) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = '<div class="loading-spinner"></div>';
    }
}

function hideLoading(elementId, originalContent) {
    const element = document.getElementById(elementId);
    if (element) {
        element.innerHTML = originalContent;
    }
}

// Auto-refresh functionality
let autoRefreshInterval;

function startAutoRefresh(interval = 30000) {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
    }
    
    autoRefreshInterval = setInterval(() => {
        updateSystemStatus();
        if (typeof refreshAnalyses === 'function') {
            refreshAnalyses();
        }
    }, interval);
}

function stopAutoRefresh() {
    if (autoRefreshInterval) {
        clearInterval(autoRefreshInterval);
        autoRefreshInterval = null;
    }
}

// API helper functions
async function apiRequest(url, options = {}) {
    try {
        const response = await fetch(url, {
            headers: {
                'Content-Type': 'application/json',
                ...options.headers
            },
            ...options
        });
        
        if (!response.ok) {
            throw new Error(`HTTP error! status: ${response.status}`);
        }
        
        return await response.json();
    } catch (error) {
        console.error('API request failed:', error);
        throw error;
    }
}

// Utility functions
function formatDateTime(dateString) {
    const date = new Date(dateString);
    return date.toLocaleString('ar-SA', {
        year: 'numeric',
        month: '2-digit',
        day: '2-digit',
        hour: '2-digit',
        minute: '2-digit'
    });
}

function formatPercentage(value) {
    return `${(value * 100).toFixed(1)}%`;
}

function getRecommendationClass(recommendation) {
    const classes = {
        'Strong Buy': 'success',
        'Buy': 'success',
        'Hold': 'warning',
        'Sell': 'danger',
        'Strong Sell': 'danger'
    };
    return classes[recommendation] || 'secondary';
}

function getSentimentClass(sentiment) {
    const classes = {
        'positive': 'success',
        'negative': 'danger',
        'neutral': 'secondary'
    };
    return classes[sentiment] || 'secondary';
}

// Crypto list management
function validateCryptoList(cryptoListText) {
    const lines = cryptoListText.split('\n');
    const validCryptos = [];
    const errors = [];
    
    lines.forEach((line, index) => {
        const crypto = line.trim();
        if (crypto) {
            if (crypto.length < 2) {
                errors.push(`السطر ${index + 1}: اسم العملة قصير جداً`);
            } else if (crypto.length > 50) {
                errors.push(`السطر ${index + 1}: اسم العملة طويل جداً`);
            } else {
                validCryptos.push(crypto);
            }
        }
    });
    
    return { validCryptos, errors };
}

// Chart helpers
function createRecommendationChart(canvasId, data) {
    const ctx = document.getElementById(canvasId);
    if (!ctx) return null;
    
    return new Chart(ctx, {
        type: 'doughnut',
        data: {
            labels: Object.keys(data),
            datasets: [{
                data: Object.values(data),
                backgroundColor: [
                    '#28a745', // Strong Buy
                    '#40c057', // Buy
                    '#ffc107', // Hold
                    '#fd7e14', // Sell
                    '#dc3545'  // Strong Sell
                ],
                borderWidth: 2,
                borderColor: '#ffffff'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'bottom',
                    labels: {
                        padding: 20,
                        usePointStyle: true
                    }
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            const label = context.label || '';
                            const value = context.parsed || 0;
                            const total = context.dataset.data.reduce((a, b) => a + b, 0);
                            const percentage = ((value / total) * 100).toFixed(1);
                            return `${label}: ${value} (${percentage}%)`;
                        }
                    }
                }
            },
            animation: {
                animateScale: true,
                animateRotate: true
            }
        }
    });
}

// Table helpers
function sortTable(tableId, columnIndex, isNumeric = false) {
    const table = document.getElementById(tableId);
    if (!table) return;
    
    const tbody = table.querySelector('tbody');
    const rows = Array.from(tbody.querySelectorAll('tr'));
    
    rows.sort((a, b) => {
        const aValue = a.cells[columnIndex].textContent.trim();
        const bValue = b.cells[columnIndex].textContent.trim();
        
        if (isNumeric) {
            return parseFloat(aValue) - parseFloat(bValue);
        } else {
            return aValue.localeCompare(bValue, 'ar');
        }
    });
    
    // Clear tbody and append sorted rows
    tbody.innerHTML = '';
    rows.forEach(row => tbody.appendChild(row));
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    // Update system status immediately
    updateSystemStatus();
    
    // Start auto-refresh
    startAutoRefresh();
    
    // Add click handlers for refresh buttons
    document.querySelectorAll('.btn-refresh').forEach(button => {
        button.addEventListener('click', function() {
            this.querySelector('i').style.transform = 'rotate(360deg)';
            setTimeout(() => {
                this.querySelector('i').style.transform = 'rotate(0deg)';
            }, 500);
        });
    });
    
    // Add tooltip support
    const tooltipTriggerList = [].slice.call(document.querySelectorAll('[data-bs-toggle="tooltip"]'));
    tooltipTriggerList.map(function (tooltipTriggerEl) {
        return new bootstrap.Tooltip(tooltipTriggerEl);
    });
});

// Cleanup on page unload
window.addEventListener('beforeunload', function() {
    stopAutoRefresh();
});

// Error handling
window.addEventListener('error', function(event) {
    console.error('JavaScript error:', event.error);
    showNotification('حدث خطأ في واجهة المستخدم. يرجى تحديث الصفحة.', 'danger');
});

// Export functions for global use
window.CryptoAnalyzer = {
    updateSystemStatus,
    showNotification,
    apiRequest,
    formatDateTime,
    formatPercentage,
    getRecommendationClass,
    getSentimentClass,
    validateCryptoList,
    createRecommendationChart,
    sortTable
};
